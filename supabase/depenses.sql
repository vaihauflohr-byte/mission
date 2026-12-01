-- =====================================================================
--  Dépenses — l'appli des dépenses du foyer (mission.ka-ilei.com/depenses/)
--  À coller dans Supabase (projet du site SI) > SQL Editor > New query > Run. Rejouable sans risque.
--  Ne touche à rien d'autre dans la base. Tout passe par la fonction « depenses » (clé de service) :
--  aucune de ces tables n'est lisible avec la clé publique du site, ni par les comptes du site SI.
--  Les photos des tickets vont dans un espace de stockage privé, « tickets ».
-- =====================================================================
-- Le foyer : un seul (la famille). Le premier téléphone le crée ; les autres le rejoignent
-- avec une invitation à usage unique (lien ou code, valable 24 heures) envoyée par un téléphone déjà relié.
-- Pour tout recommencer : delete from public.dep_foyers;  (efface aussi téléphones, codes et documents)
create table if not exists public.dep_foyers (
  id   uuid primary key default gen_random_uuid(),
  nom  text not null default 'Notre foyer' check (char_length(nom) between 1 and 60),
  cree timestamptz not null default now()
);

-- Chaque téléphone relié a son jeton (seule son empreinte SHA-256 est gardée) ; « retirer » le coupe.
create table if not exists public.dep_appareils (
  id         uuid primary key default gen_random_uuid(),
  foyer_id   uuid not null references public.dep_foyers(id) on delete cascade,
  jeton_hash text not null unique check (jeton_hash ~ '^[0-9a-f]{64}$'),
  nom        text not null default 'Téléphone' check (char_length(nom) between 1 and 60),
  qui        text check (qui is null or char_length(qui) <= 40),
  cree       timestamptz not null default now(),
  vu         timestamptz not null default now(),
  retire     timestamptz
);
create index if not exists dep_appareils_foyer on public.dep_appareils(foyer_id);

create table if not exists public.dep_codes (
  code_hash text primary key check (code_hash ~ '^[0-9a-f]{64}$'),
  foyer_id  uuid not null references public.dep_foyers(id) on delete cascade,
  expire    timestamptz not null,
  utilise   timestamptz
);

-- Les documents du foyer : « reglages » et un par année (« annee-2026 »…), mis à plat en entrées datées,
-- comme les documents perso de Mission : donnees = { e: { <id>: { v: <valeur>, m: <ms> } }, x: { <id>: <ms> } }
create table if not exists public.dep_docs (
  foyer_id uuid not null references public.dep_foyers(id) on delete cascade,
  cle      text not null check (cle ~ '^[a-z][a-z0-9-]{0,39}$'),
  donnees  jsonb not null default '{"e":{},"x":{}}'::jsonb,
  maj      timestamptz not null default now(),
  primary key (foyer_id, cle)
);

-- Réglages de départ du foyer (montants des enveloppes, étapes de la paie, objectif d'épargne…), copiés dans le foyer
-- quand le premier téléphone le crée. Ils ne sont pas dans ce dépôt, qui est public : ils se collent à part, dans le SQL Editor.
create table if not exists public.dep_modele (
  cle     text primary key check (cle ~ '^[a-z][a-z0-9-]{0,39}$'),
  donnees jsonb not null
);

-- Compteurs (lectures de tickets par jour, essais de codes…)
create table if not exists public.dep_compteurs (
  cle   text primary key,
  n     integer not null default 0,
  debut timestamptz not null default now()
);

alter table public.dep_foyers    enable row level security;
alter table public.dep_appareils enable row level security;
alter table public.dep_codes     enable row level security;
alter table public.dep_docs      enable row level security;
alter table public.dep_compteurs enable row level security;
alter table public.dep_modele    enable row level security;
-- aucune règle : rien n'est lisible ni modifiable avec les clés du site ; seule la clé de service (la fonction) y accède
revoke all on public.dep_foyers, public.dep_appareils, public.dep_codes, public.dep_docs, public.dep_compteurs, public.dep_modele
  from anon, authenticated;

-- ---------------------------------------------------------------------
-- Qui appelle ? Le téléphone dont le jeton a cette empreinte (et la date où on l'a vu, au plus une fois par 10 min).
create or replace function public.dep_appareil(p_jeton_hash text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare a public.dep_appareils; f public.dep_foyers;
begin
  select * into a from dep_appareils where jeton_hash = p_jeton_hash and retire is null;
  if not found then return null; end if;
  select * into f from dep_foyers where id = a.foyer_id;
  if a.vu < now() - interval '10 minutes' then update dep_appareils set vu = now() where id = a.id; end if;
  return jsonb_build_object('appareil', a.id, 'foyer', a.foyer_id, 'foyer_nom', f.nom, 'nom', a.nom, 'qui', a.qui);
end $$;

-- Le premier téléphone crée le foyer (une seule fois : ensuite, on rejoint avec un code).
create or replace function public.dep_creer(p_jeton_hash text, p_nom text, p_qui text, p_foyer_nom text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare f uuid; a uuid;
begin
  perform pg_advisory_xact_lock(hashtext('dep_creer'));
  if exists (select 1 from dep_foyers) then return null; end if;
  insert into dep_foyers(nom) values (coalesce(nullif(left(trim(p_foyer_nom), 60), ''), 'Notre foyer')) returning id into f;
  insert into dep_appareils(foyer_id, jeton_hash, nom, qui)
    values (f, p_jeton_hash, coalesce(nullif(left(trim(p_nom), 60), ''), 'Téléphone'), nullif(left(trim(p_qui), 40), ''))
    returning id into a;
  insert into dep_docs(foyer_id, cle, donnees) select f, cle, donnees from dep_modele on conflict do nothing;
  return jsonb_build_object('appareil', a, 'foyer', f);
end $$;

-- Une invitation pour relier un autre téléphone (usage unique, 24 heures : le lien peut partir par message).
create or replace function public.dep_nouveau_code(p_foyer uuid, p_code_hash text)
returns timestamptz language plpgsql security definer set search_path = public as $$
declare e timestamptz := now() + interval '24 hours';
begin
  delete from dep_codes where expire < now() - interval '1 day';
  insert into dep_codes(code_hash, foyer_id, expire) values (p_code_hash, p_foyer, e);
  return e;
end $$;

create or replace function public.dep_rejoindre(p_code_hash text, p_jeton_hash text, p_nom text, p_qui text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare c public.dep_codes; a uuid;
begin
  select * into c from dep_codes where code_hash = p_code_hash for update;
  if not found or c.utilise is not null or c.expire < now() then return null; end if;
  update dep_codes set utilise = now() where code_hash = p_code_hash;
  insert into dep_appareils(foyer_id, jeton_hash, nom, qui)
    values (c.foyer_id, p_jeton_hash, coalesce(nullif(left(trim(p_nom), 60), ''), 'Téléphone'), nullif(left(trim(p_qui), 40), ''))
    returning id into a;
  return jsonb_build_object('appareil', a, 'foyer', c.foyer_id);
end $$;

-- Compte un usage dans une fenêtre de temps ; faux si la limite est atteinte.
create or replace function public.dep_compter(p_cle text, p_max integer, p_secondes integer)
returns boolean language plpgsql security definer set search_path = public as $$
declare r public.dep_compteurs;
begin
  insert into dep_compteurs(cle, n, debut) values (p_cle, 0, now()) on conflict (cle) do nothing;
  select * into r from dep_compteurs where cle = p_cle for update;
  if r.debut < now() - make_interval(secs => p_secondes) then
    update dep_compteurs set n = 1, debut = now() where cle = p_cle;
    return true;
  end if;
  if r.n >= p_max then return false; end if;
  update dep_compteurs set n = n + 1 where cle = p_cle;
  return true;
end $$;

-- Réunit des entrées dans un document sans rien perdre (même règle que perso_fusion de Mission) : pour chaque
-- entrée, la plus récente gagne ; une entrée effacée disparaît si elle n'a pas été modifiée depuis son effacement ;
-- les effacements de plus de 400 jours sont oubliés.
create or replace function public.dep_fusion(p_foyer uuid, p_cle text, p_donnees jsonb)
returns void language plpgsql security definer set search_path = public as $$
declare
  e jsonb; x jsonb; k text; v jsonb; n int := 0;
  limite numeric := extract(epoch from now()) * 1000 - 400::numeric * 86400000;
begin
  if p_foyer is null then raise exception 'NON_AUTORISE' using errcode = '42501'; end if;
  if p_cle is null or p_cle !~ '^[a-z][a-z0-9-]{0,39}$' then raise exception 'CLE' using errcode = '22023'; end if;
  if p_donnees is null or jsonb_typeof(p_donnees) <> 'object' then return; end if;
  if pg_column_size(p_donnees) > 3000000 then raise exception 'TROP_GROS' using errcode = '22023'; end if;
  insert into dep_docs(foyer_id, cle) values (p_foyer, p_cle) on conflict do nothing;
  select coalesce(donnees->'e', '{}'::jsonb), coalesce(donnees->'x', '{}'::jsonb) into e, x
    from dep_docs where foyer_id = p_foyer and cle = p_cle for update;
  if jsonb_typeof(p_donnees->'x') = 'object' then
    for k, v in select * from jsonb_each(p_donnees->'x') loop
      if jsonb_typeof(v) = 'number' and (x->k is null or (x->>k)::numeric < (v#>>'{}')::numeric) then
        x := x || jsonb_build_object(k, v); n := n + 1;
      end if;
    end loop;
  end if;
  if jsonb_typeof(p_donnees->'e') = 'object' then
    for k, v in select * from jsonb_each(p_donnees->'e') loop
      if jsonb_typeof(v) = 'object' and jsonb_typeof(v->'m') = 'number' and v ? 'v'
         and (e->k is null or (e->k->>'m')::numeric < (v->>'m')::numeric) then
        e := e || jsonb_build_object(k, jsonb_build_object('v', v->'v', 'm', v->'m')); n := n + 1;
      end if;
    end loop;
  end if;
  if n > 0 then
    select coalesce(jsonb_object_agg(t.key, t.value), '{}'::jsonb) into e from jsonb_each(e) t
      where not (x ? t.key and (t.value->>'m')::numeric <= (x->>t.key)::numeric);
    select coalesce(jsonb_object_agg(t.key, t.value), '{}'::jsonb) into x from jsonb_each(x) t
      where (t.value#>>'{}')::numeric > limite;
    if pg_column_size(jsonb_build_object('e', e, 'x', x)) > 6000000 then raise exception 'TROP_GROS' using errcode = '22023'; end if;
    update dep_docs set donnees = jsonb_build_object('e', e, 'x', x), maj = clock_timestamp()
      where foyer_id = p_foyer and cle = p_cle;
  end if;
end $$;

-- Synchronisation d'un téléphone : réunit ce qu'il envoie, puis lui renvoie chaque document qu'il a modifié
-- ou qui a changé depuis la dernière fois (p_connus : { <clé>: <date en ms du document qu'il a> }).
create or replace function public.dep_synchro(p_foyer uuid, p_docs jsonb, p_connus jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare k text; v jsonb; r record; res jsonb := '{}'::jsonb; connu numeric; m numeric;
begin
  if p_foyer is null then raise exception 'NON_AUTORISE' using errcode = '42501'; end if;
  if jsonb_typeof(p_docs) = 'object' then
    for k, v in select * from jsonb_each(p_docs) loop
      perform dep_fusion(p_foyer, k, v);
    end loop;
  end if;
  for r in select cle, donnees, maj from dep_docs where foyer_id = p_foyer loop
    m := floor(extract(epoch from r.maj) * 1000);
    connu := case when jsonb_typeof(p_connus->r.cle) = 'number' then (p_connus->>r.cle)::numeric else -1 end;
    if (jsonb_typeof(p_docs) = 'object' and p_docs ? r.cle) or m > connu then
      res := res || jsonb_build_object(r.cle, jsonb_build_object('e', r.donnees->'e', 'x', r.donnees->'x', 'maj', m));
    else
      res := res || jsonb_build_object(r.cle, jsonb_build_object('maj', m));
    end if;
  end loop;
  return res;
end $$;

revoke all on function public.dep_appareil(text) from public, anon, authenticated;
revoke all on function public.dep_creer(text, text, text, text) from public, anon, authenticated;
revoke all on function public.dep_nouveau_code(uuid, text) from public, anon, authenticated;
revoke all on function public.dep_rejoindre(text, text, text, text) from public, anon, authenticated;
revoke all on function public.dep_compter(text, integer, integer) from public, anon, authenticated;
revoke all on function public.dep_fusion(uuid, text, jsonb) from public, anon, authenticated;
revoke all on function public.dep_synchro(uuid, jsonb, jsonb) from public, anon, authenticated;
grant execute on function public.dep_appareil(text) to service_role;
grant execute on function public.dep_creer(text, text, text, text) to service_role;
grant execute on function public.dep_nouveau_code(uuid, text) to service_role;
grant execute on function public.dep_rejoindre(text, text, text, text) to service_role;
grant execute on function public.dep_compter(text, integer, integer) to service_role;
grant execute on function public.dep_fusion(uuid, text, jsonb) to service_role;
grant execute on function public.dep_synchro(uuid, jsonb, jsonb) to service_role;
grant all on public.dep_foyers, public.dep_appareils, public.dep_codes, public.dep_docs, public.dep_compteurs, public.dep_modele
  to service_role;

-- ---------------------------------------------------------------------
-- Photos des tickets : espace privé (aucune règle d'accès : seule la fonction, avec la clé de service, y lit et écrit ;
-- le téléphone reçoit un lien signé valable 10 minutes pour afficher une photo). 3 Mo au plus par photo.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('tickets', 'tickets', false, 3145728, array['image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do update set public = false, file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;
