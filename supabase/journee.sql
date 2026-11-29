-- =====================================================================
--  Ma journée — la Todolist d'Olivier (mission.ka-ilei.com/?todo) et ce que ses applications savent de ses journées
--  À coller UNE FOIS dans Supabase (projet du site SI) > SQL Editor > New query > Run.
--  Rejouable sans risque. Ne touche à rien d'autre dans la base (s'appuie sur public.is_prof() du site SI).
-- =====================================================================
-- perso : une ligne par professeur et par « document » :
--   priere (journal de prière), versets, lectures, todo (la Todolist) : écrits par Mission et la Todolist ;
--   agreg : séances d'entraînement à l'agrégation (si.ka-ilei.com/agreg) ;
--   course : sorties Strava par jour et bilans : bilans du soir (fonction journee).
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
create policy perso_prof on public.perso for all to authenticated
  using (public.is_prof() and user_id = auth.uid())
  with check (public.is_prof() and user_id = auth.uid());
revoke all on public.perso from anon, authenticated;
grant select, insert, update on public.perso to authenticated;

-- Réunit des entrées dans un document sans rien perdre : pour chaque entrée, la plus récente gagne ;
-- une entrée effacée disparaît si elle n'a pas été modifiée depuis son effacement.
-- Renvoie le document réuni (et sa date) : l'appareil s'en sert pour se mettre à jour.
create or replace function public.perso_fusionner(p_cle text, p_donnees jsonb default '{}'::jsonb)
returns jsonb language plpgsql security invoker set search_path = public as $$
declare
  uid uuid := auth.uid();
  e jsonb; x jsonb; k text; v jsonb; n int := 0;
  limite numeric := extract(epoch from now()) * 1000 - 180::numeric * 86400000;
  d timestamptz;
begin
  if uid is null or not public.is_prof() then raise exception 'NON_AUTORISE' using errcode = '42501'; end if;
  if p_cle is null or p_cle !~ '^[a-z][a-z0-9-]{0,39}$' then raise exception 'CLE' using errcode = '22023'; end if;
  if p_donnees is null then p_donnees := '{}'::jsonb; end if;
  if pg_column_size(p_donnees) > 2000000 then raise exception 'TROP_GROS' using errcode = '22023'; end if;
  insert into perso(user_id, cle) values (uid, p_cle) on conflict do nothing;
  select coalesce(donnees->'e', '{}'::jsonb), coalesce(donnees->'x', '{}'::jsonb) into e, x
    from perso where user_id = uid and cle = p_cle for update;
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
      where user_id = uid and cle = p_cle returning maj into d;
  else
    select maj into d from perso where user_id = uid and cle = p_cle;
  end if;
  return jsonb_build_object('e', e, 'x', x, 'maj', floor(extract(epoch from d) * 1000));
end $$;
revoke all on function public.perso_fusionner(text, jsonb) from public, anon;
grant execute on function public.perso_fusionner(text, jsonb) to authenticated;

-- Strava : l'application Strava d'Olivier et ses jetons. Aucune règle d'accès : seule la fonction journee
-- (clé de service) la lit et l'écrit ; ni le site ni un élève ne peuvent la voir.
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
