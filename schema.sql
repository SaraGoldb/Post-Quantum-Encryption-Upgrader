create table files (
  id bigint generated always as identity primary key,
  file_name text not null,
  file_type text not null,
  file_size int,
  created_at timestamptz default now() not null,
  dept text,
  sensitivity int default 0 check (sensitivity between 0 and 5) not null,
  keep_until date default (current_date + interval '10 years') not null,
  encryption_type text not null check (encryption_type in ('RSA', 'ML-KEM')),
  key_size int,
  upgraded_at timestamptz default null,
  shared_externally boolean not null,
  customer_count int,
  contains_ssn boolean not null,
  contains_cc boolean not null,
  contains_bday boolean not null,
  contains_bank_account_num boolean not null,
  contains_govt_id boolean not null,
  contains_biometric boolean not null
);

-- block access through Supabase's public web address
alter table files enable row level security;