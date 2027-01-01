-- Tables, storage bucket and row-level security used by the backend.
--
-- The columns are inferred from backend/database/supabase.py. For a NEW
-- project, run the whole file in the Supabase SQL editor. For an EXISTING
-- project, compare it with your tables first: "create table if not exists"
-- does not alter tables that are already there.

create table if not exists public.saved_resumes (
    id           uuid primary key default gen_random_uuid(),
    user_id      uuid not null references auth.users (id) on delete cascade,
    filename     text not null,
    storage_path text not null,
    uploaded_at  timestamptz not null default now()
);

create table if not exists public.job_descriptions (
    id               uuid primary key default gen_random_uuid(),
    user_id          uuid not null references auth.users (id) on delete cascade,
    job_title        text,
    company          text,
    description      text not null default '',
    requirements     text default '',
    required_skills  jsonb not null default '[]',
    preferred_skills jsonb not null default '[]',
    keywords         jsonb not null default '[]',
    created_at       timestamptz not null default now()
);

-- "on delete set null" keeps past analyses when their resume or job
-- description is deleted.
create table if not exists public.analyses (
    id                 uuid primary key default gen_random_uuid(),
    user_id            uuid not null references auth.users (id) on delete cascade,
    filename           text,
    resume_id          uuid references public.saved_resumes (id) on delete set null,
    job_description_id uuid references public.job_descriptions (id) on delete set null,
    ats_score          double precision not null default 0,
    keyword_match      double precision not null default 0,
    missing_keywords   jsonb not null default '[]',
    analysis_result    jsonb not null,
    created_at         timestamptz not null default now()
);

create index if not exists saved_resumes_user_idx on public.saved_resumes (user_id);
create index if not exists job_descriptions_user_idx on public.job_descriptions (user_id);
create index if not exists analyses_user_idx on public.analyses (user_id);

-- Row-level security: users can only touch their own rows.
alter table public.saved_resumes    enable row level security;
alter table public.job_descriptions enable row level security;
alter table public.analyses         enable row level security;

drop policy if exists "own resumes" on public.saved_resumes;
create policy "own resumes" on public.saved_resumes
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists "own job descriptions" on public.job_descriptions;
create policy "own job descriptions" on public.job_descriptions
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists "own analyses" on public.analyses;
create policy "own analyses" on public.analyses
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

-- Private bucket; files are stored as <user_id>/<uuid>.<ext>.
insert into storage.buckets (id, name, public)
values ('resumes', 'resumes', false)
on conflict (id) do nothing;

drop policy if exists "own resume files" on storage.objects;
create policy "own resume files" on storage.objects
    for all to authenticated
    using (
        bucket_id = 'resumes'
        and (storage.foldername(name))[1] = (select auth.uid())::text
    )
    with check (
        bucket_id = 'resumes'
        and (storage.foldername(name))[1] = (select auth.uid())::text
    );
