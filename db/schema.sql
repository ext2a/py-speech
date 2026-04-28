create table if not exists calls (
  call_sid text primary key,
  status text not null,
  from_number text,
  to_number text,
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  duration_seconds integer,
  metadata jsonb not null default '{}'::jsonb
);

create table if not exists transcript_segments (
  id bigserial primary key,
  call_sid text not null references calls(call_sid) on delete cascade,
  speaker text not null,
  start_ms integer not null,
  end_ms integer not null,
  japanese_text text not null,
  english_text text not null,
  confidence numeric,
  created_at timestamptz not null default now()
);

create index if not exists idx_transcript_segments_call_time
  on transcript_segments(call_sid, start_ms);

create table if not exists summaries (
  id bigserial primary key,
  call_sid text not null references calls(call_sid) on delete cascade,
  type text not null check (type in ('live', 'final')),
  content jsonb not null,
  created_at timestamptz not null default now()
);

create table if not exists audio_recordings (
  id bigserial primary key,
  call_sid text not null references calls(call_sid) on delete cascade,
  storage_uri text not null,
  codec text not null default 'pcm_s16le',
  sample_rate integer not null default 16000,
  created_at timestamptz not null default now()
);

create table if not exists account_settings (
  id bigserial primary key,
  account_id text not null unique,
  settings jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
