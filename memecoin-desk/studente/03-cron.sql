-- Sezione memecoin · lo studente va in moto. Due lavori nuovi, SOLO additivi: non toccano i 5
-- lavori del desk (jobid 1-5). Si applicano quando si decide di accendere lo studente.
--   per tornare indietro:  select cron.unschedule('studente-exits'); select cron.unschedule('studente-apply');
select cron.schedule('studente-apply', '* * * * *', $$select public.studente_apply_orders()$$);
select cron.schedule('studente-exits', '15 seconds', $$select public.studente_exits()$$);
