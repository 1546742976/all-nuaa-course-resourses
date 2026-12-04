create table public.learning_records (
  user_id uuid not null references auth.users(id) on delete cascade,
  course_id text not null,
  kind text not null check (kind in ('answer','position','ai','settings')),
  item_id text not null,
  value jsonb not null check (jsonb_typeof(value) = 'object'),
  primary key (user_id, course_id, kind, item_id)
);
alter table public.learning_records enable row level security;
revoke all privileges on public.learning_records from public, anon, authenticated;
grant select, insert, update, delete on public.learning_records to authenticated;
create policy own_learning_records on public.learning_records
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));
