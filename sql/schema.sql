-- One row for each team at the bank
-- e.g. loan, tax
create table departments (
  name text primary key
);

-- One row for each type of file, and the team that owns it
-- e.g. mortgage -> loan, W9 -> tax
create table file_types (
  name text primary key,
  -- must match a name in departments
  department text not null references departments(name)
);

-- Things that make a file riskier, and how many risk points it has
-- e.g. ssn, cc, shared_externally
create table risk_factors (
  name text primary key,
  -- how much risk it adds, from 0 to 5
  points int not null check (points between 0 and 5)
);

-- One row for each file
create table files (
  -- a unique number, filled in automatically
  id bigint generated always as identity primary key,
  file_name text not null,
  -- must match a name in file_types
  file_type text not null references file_types(name),
  -- size in bytes
  file_size bigint,
  created_at timestamptz not null default now(),
  -- how many customers a leak would affect
  customer_count int not null default 0 check (customer_count >= 0),
  -- the file must stay secret until this date
  keep_until date not null default (current_date + interval '10 years'),
  -- only these two spellings are allowed
  encryption_type text not null check (encryption_type in ('RSA', 'ML-KEM')),
  -- public key size in bits; only compare sizes within the same encryption type
  -- NOTE: ML-KEM is not safer because of key size, but because of the underlying math
  key_size int,
    -- the file's AES key, locked with RSA or ML-KEM
  encrypted_key bytea not null,
  -- the sealed ML-KEM shared secret; empty for RSA files
  encapsulated_secret bytea,
  -- empty means not upgraded yet
  upgraded_at timestamptz
);

-- One row for each risk factor found in each file
-- e.g. file_id 1 -> ssn, file_id 1 -> cc, file_id 2 -> govt_id
create table file_risk_factors (
  -- must match an id in files; deleting a file deletes its rows here
  file_id bigint not null references files(id) on delete cascade,
  -- must match a name in risk_factors
  risk_factor text not null references risk_factors(name),
  -- stops the same pair being added twice
  primary key (file_id, risk_factor)
);

-- One row for each upgrade, so we have a history; rows are only added, never changed
create table upgrades (
  id bigint generated always as identity primary key,
  -- which file was upgraded; if the file is deleted, delete its history too
  file_id bigint not null references files(id) on delete cascade,
  -- the RSA key size it had before, in bits
  old_key_size int not null,
  -- when it was upgraded; filled in automatically
  upgraded_at timestamptz not null default now()
);

-- Block access through Supabase's public web address
alter table departments enable row level security;
alter table file_types enable row level security;
alter table risk_factors enable row level security;
alter table files enable row level security;
alter table file_risk_factors enable row level security;
alter table upgrades enable row level security;