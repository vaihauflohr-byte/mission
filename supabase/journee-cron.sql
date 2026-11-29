-- =====================================================================
--  Ma journée — l'horloge de la Todolist : toutes les 15 minutes, la fonction journee regarde s'il est l'heure
--  du rappel (19 h), du bilan du soir (20 h ; le vendredi 15 h 30 et 16 h 30, avant le sabbat ; rien le samedi)
--  ou du bilan de la semaine (dimanche 20 h 30), heure de Tahiti, et envoie les notifications.
--  À coller dans Supabase > SQL Editor après supabase/journee.sql. Rejouable : le travail est remplacé, pas doublé.
-- =====================================================================
create extension if not exists pg_cron with schema pg_catalog;
create extension if not exists pg_net with schema extensions;

select cron.schedule('journee-horloge', '*/15 * * * *', $cron$
  select net.http_post(
    url := 'https://zhxbjarkimttlmfvvcyb.supabase.co/functions/v1/journee',
    body := jsonb_build_object('action', 'horloge', 'cle', (select valeur from public.journee_reglages where cle = 'horloge')),
    headers := '{"Content-Type": "application/json"}'::jsonb,
    timeout_milliseconds := 60000
  );
$cron$);
