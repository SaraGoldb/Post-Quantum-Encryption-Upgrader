-- Teams at the bank
insert into departments (name) values
  ('accounts'),
  ('credit_cards'),
  ('loans'),
  ('payments'),
  ('investments'),
  ('tax'),
  ('compliance'),
  ('fraud'),
  ('legal'),
  ('it'),
  ('hr'),
  ('marketing'),
  ('customer_service');

-- Each type of file, and the team that owns it
insert into file_types (name, department) values
  -- checking and savings accounts
  ('account_application', 'accounts'),
  ('signature_card', 'accounts'),
  ('bank_statement', 'accounts'),
  ('check_image', 'accounts'),
  ('account_closure', 'accounts'),
  -- credit cards
  ('card_application', 'credit_cards'),
  ('card_agreement', 'credit_cards'),
  ('card_statement', 'credit_cards'),
  ('card_dispute', 'credit_cards'),
  -- borrowing money
  ('loan_application', 'loans'),
  ('mortgage', 'loans'),
  ('auto_loan', 'loans'),
  ('student_loan', 'loans'),
  ('credit_report', 'loans'),
  ('pay_stub', 'loans'),
  ('home_appraisal', 'loans'),
  -- moving money
  ('wire_transfer', 'payments'),
  ('direct_deposit_form', 'payments'),
  ('automatic_payment_form', 'payments'),
  ('stop_payment_request', 'payments'),
  -- stocks and retirement savings
  ('brokerage_statement', 'investments'),
  ('trade_confirmation', 'investments'),
  ('retirement_plan', 'investments'),
  ('beneficiary_form', 'investments'),
  -- tax forms
  ('form_w9', 'tax'), -- gives the bank a customer's ssn
  ('form_w8ben', 'tax'), -- like a w9, for people outside the US
  ('form_1099_int', 'tax'), -- interest earned
  ('form_1099_div', 'tax'), -- dividends earned
  ('form_1099_b', 'tax'), -- investments sold
  ('form_1099_r', 'tax'), -- retirement money taken out
  ('form_1099_c', 'tax'), -- debt the bank forgave
  ('form_1098', 'tax'), -- mortgage interest paid
  ('form_1098_e', 'tax'), -- student loan interest paid
  ('form_5498', 'tax'), -- retirement money put in
  -- following banking laws
  ('id_verification', 'compliance'),
  ('suspicious_activity_report', 'compliance'),
  ('large_cash_report', 'compliance'),
  ('audit_report', 'compliance'),
  ('risk_assessment', 'compliance'),
  -- stolen money and identities
  ('fraud_report', 'fraud'),
  ('identity_theft_claim', 'fraud'),
  ('investigation_file', 'fraud'),
  -- agreements and court cases
  ('contract', 'legal'),
  ('lawsuit', 'legal'),
  ('subpoena', 'legal'),
  ('power_of_attorney', 'legal'),
  -- the bank's computer systems
  ('biometric_login', 'it'),
  ('access_log', 'it'),
  ('database_backup', 'it'),
  ('security_incident', 'it'),
  -- the bank's own employees
  ('job_application', 'hr'),
  ('background_check', 'hr'),
  ('employee_record', 'hr'),
  ('payroll', 'hr'),
  ('form_w2', 'hr'), -- yearly pay and tax withheld
  ('form_w4', 'hr'), -- how much tax to withhold
  -- advertising
  ('flyer', 'marketing'),
  ('mailing_list', 'marketing'),
  ('customer_survey', 'marketing'),
  ('press_release', 'marketing'),
  -- helping customers
  ('support_call', 'customer_service'),
  ('complaint', 'customer_service'),
  ('address_change', 'customer_service');

-- Each risk factor, and how many points it adds
insert into risk_factors (name, points) values
  ('ssn', 5),
  ('biometric', 5),
  ('govt_id', 4), -- license or passport info
  ('bday', 2),
  ('contact_info', 1), -- address, phone or email
  ('bank_acct_num', 3),
  ('cc', 3),
  ('shared_externally', 2);