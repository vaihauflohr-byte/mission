-- =====================================================================
--  Ma journée — la Todolist d'Olivier (mission.ka-ilei.com/?todo) et ce que ses applications savent de ses journées
--  À coller dans Supabase (projet du site SI) > SQL Editor > New query > Run, puis supabase/journee-cron.sql.
--  Rejouable sans risque. Ne touche à rien d'autre dans la base (s'appuie sur public.is_prof() du site SI).
-- =====================================================================
-- perso : une ligne par professeur et par « document » :
--   priere (journal de prière), versets, lectures, todo (la Todolist) : écrits par Mission et la Todolist ;
--   agreg : séances d'entraînement à l'agrégation et révisions à venir (si.ka-ilei.com/agreg) ;
--   course : sorties Strava par jour et bilans : bilans du soir et de la semaine (fonction journee).
-- donnees = { e: { <id>: { v: <valeur>, m: <date de la modification, en ms> } }, x: { <id>: <date de l'effacement, en ms> } }
create table if not exists public.perso (
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  cle     text not null check (cle ~ '^[a-z][a-z0-9-]{0,39}$'),
  donnees jsonb not null default '{"e":{},"x":{}}'::jsonb,
  maj     timestamptz not null default now(),
  primary key (user_id, cle)
);
alter table public.perso enable row level security;
drop policy if exists perso_prof on public.perso;
create policy perso_prof on public.perso for select to authenticated
  using (public.is_prof() and user_id = auth.uid());
revoke all on public.perso from anon, authenticated;
grant select on public.perso to authenticated;

-- Réunit des entrées dans un document sans rien perdre : pour chaque entrée, la plus récente gagne ;
-- une entrée effacée disparaît si elle n'a pas été modifiée depuis son effacement ; les effacements de plus
-- de 180 jours sont oubliés. Renvoie le document réuni (et sa date). Réservée à la fonction journee (clé de service).
create or replace function public.perso_fusion(p_user uuid, p_cle text, p_donnees jsonb default '{}'::jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  e jsonb; x jsonb; k text; v jsonb; n int := 0;
  limite numeric := extract(epoch from now()) * 1000 - 180::numeric * 86400000;
  d timestamptz;
begin
  if p_user is null then raise exception 'NON_AUTORISE' using errcode = '42501'; end if;
  if p_cle is null or p_cle !~ '^[a-z][a-z0-9-]{0,39}$' then raise exception 'CLE' using errcode = '22023'; end if;
  if p_donnees is null then p_donnees := '{}'::jsonb; end if;
  if pg_column_size(p_donnees) > 2000000 then raise exception 'TROP_GROS' using errcode = '22023'; end if;
  insert into perso(user_id, cle) values (p_user, p_cle) on conflict do nothing;
  select coalesce(donnees->'e', '{}'::jsonb), coalesce(donnees->'x', '{}'::jsonb) into e, x
    from perso where user_id = p_user and cle = p_cle for update;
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
    update perso set donnees = jsonb_build_object('e', e, 'x', x), maj = now()
      where user_id = p_user and cle = p_cle returning maj into d;
  else
    select maj into d from perso where user_id = p_user and cle = p_cle;
  end if;
  return jsonb_build_object('e', e, 'x', x, 'maj', floor(extract(epoch from d) * 1000));
end $$;
revoke all on function public.perso_fusion(uuid, text, jsonb) from public, anon, authenticated;
grant execute on function public.perso_fusion(uuid, text, jsonb) to service_role;

-- La même chose pour le professeur connecté (Mission, la Todolist, l'agrégation), sur ses propres documents.
create or replace function public.perso_fusionner(p_cle text, p_donnees jsonb default '{}'::jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null or not public.is_prof() then raise exception 'NON_AUTORISE' using errcode = '42501'; end if;
  return public.perso_fusion(auth.uid(), p_cle, p_donnees);
end $$;
revoke all on function public.perso_fusionner(text, jsonb) from public, anon;
grant execute on function public.perso_fusionner(text, jsonb) to authenticated;

-- Ce qui attend le professeur sur le site SI : erreurs signalées par les élèves, schémas envoyés pas encore
-- ouverts, documents de projet déposés pas encore vus (avec les classes concernées).
create or replace function public.journee_travail_si()
returns jsonb language plpgsql stable security invoker set search_path = public as $$
declare r jsonb := '{}'::jsonb; n int; niv text;
begin
  if current_user <> 'service_role' and not public.is_prof() then raise exception 'NON_AUTORISE' using errcode = '42501'; end if;
  if to_regclass('public.signalements') is not null then
    execute 'select count(*), string_agg(distinct e.niveau, '', '') from public.signalements s left join public.eleves e on e.id = s.eleve_id where s.statut = ''nouveau'''
      into n, niv;
    r := r || jsonb_build_object('signalements', jsonb_build_object('n', n, 'niveaux', niv));
  end if;
  if to_regclass('public.schemas_eleves') is not null then
    execute 'select count(*), string_agg(distinct e.niveau, '', '') from public.schemas_eleves s left join public.eleves e on e.id = s.eleve_id
      where s.envoye_le is not null and (s.vu_le is null or s.vu_le < s.envoye_le)' into n, niv;
    r := r || jsonb_build_object('schemas', jsonb_build_object('n', n, 'niveaux', niv));
  end if;
  if to_regclass('public.depots') is not null then
    execute 'select count(*), string_agg(distinct e.niveau, '', '') from public.depots d left join public.eleves e on e.id = d.eleve_id
      where d.depose_le is not null and d.retire_le is null and (d.vu_le is null or d.vu_le < d.depose_le)' into n, niv;
    r := r || jsonb_build_object('depots', jsonb_build_object('n', n, 'niveaux', niv));
  end if;
  return r;
end $$;
revoke all on function public.journee_travail_si() from public, anon;
grant execute on function public.journee_travail_si() to authenticated, service_role;

-- Les tables suivantes n'ont aucune règle d'accès : seule la fonction journee (clé de service) les lit et les écrit.
-- Strava : l'application Strava d'Olivier et ses jetons.
create table if not exists public.strava_lien (
  user_id       uuid primary key references auth.users on delete cascade,
  client_id     text,
  client_secret text,
  etat          text unique,
  etat_expire   timestamptz,
  athlete_id    bigint,
  athlete_nom   text,
  access_token  text,
  refresh_token text,
  expire_a      bigint,
  synchro       timestamptz,
  maj           timestamptz not null default now()
);
alter table public.strava_lien enable row level security;
revoke all on public.strava_lien from anon, authenticated;

-- Notifications : un abonnement par appareil où la Todolist les a activées.
create table if not exists public.push_abonnements (
  endpoint      text primary key check (endpoint ~ '^https://'),
  user_id       uuid not null references auth.users on delete cascade,
  p256dh        text not null,
  auth          text not null,
  appareil      text,
  cree          timestamptz not null default now(),
  dernier_envoi timestamptz,
  echecs        int not null default 0
);
alter table public.push_abonnements enable row level security;
revoke all on public.push_abonnements from anon, authenticated;

-- Réglages de la fonction : clés VAPID des notifications (créées par la fonction), secret de l'horloge.
create table if not exists public.journee_reglages (
  cle    text primary key,
  valeur text not null,
  maj    timestamptz not null default now()
);
alter table public.journee_reglages enable row level security;
revoke all on public.journee_reglages from anon, authenticated;
insert into public.journee_reglages (cle, valeur)
  values ('horloge', replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', ''))
  on conflict (cle) do nothing;

-- Ce que l'horloge a déjà envoyé (rappel, bilan, semaine), pour ne jamais l'envoyer deux fois.
create table if not exists public.journee_envois (
  user_id uuid not null references auth.users on delete cascade,
  sorte   text not null,
  jour    date not null,
  envoye  timestamptz not null default now(),
  primary key (user_id, sorte, jour)
);
alter table public.journee_envois enable row level security;
revoke all on public.journee_envois from anon, authenticated;
