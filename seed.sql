-- Teams at the bank
insert into departments (name) values
  ('loans'),
  ('tax'),
  ('marketing');

-- Each type of file, and the team that owns it
insert into file_types (name, department) values
  ('mortgage', 'loans'),
  ('flyer', 'marketing');

-- Each risk factor, and how many points it adds
insert into risk_factors (name, points) values
  ('bank_acct_num', 2),
  ('cc', 4),
  ('shared_externally', 3),
  ('ssn', 5),
  ('govt_id', 4),
  ('biometric', 2),
  ('bday', 1);