# What each type of file is usually like
# years: how long it must stay secret (0 means it's already public)
# risks: which risk factors it contains
FILE_TYPES = {
    # accounts
    "account_application": {"years": 30, "risks": ["ssn", "govt_id", "bday", "contact_info"]},
    "signature_card": {"years": 10, "risks": ["bank_acct_num", "contact_info"]},
    "bank_statement": {"years": 7, "risks": ["bank_acct_num", "contact_info"]},
    "check_image": {"years": 7, "risks": ["bank_acct_num", "contact_info"]},
    "account_closure": {"years": 7, "risks": ["bank_acct_num", "contact_info"]},
    # credit cards
    "card_application": {"years": 30, "risks": ["ssn", "bday", "contact_info"]},
    "card_agreement": {"years": 7, "risks": ["contact_info"]},
    "card_statement": {"years": 7, "risks": ["cc", "contact_info"]},
    "card_dispute": {"years": 5, "risks": ["cc", "contact_info"]},
    # loans
    "loan_application": {"years": 30, "risks": ["ssn", "bday", "bank_acct_num", "contact_info"]},
    "mortgage": {"years": 30, "risks": ["ssn", "bday", "bank_acct_num", "contact_info"]},
    "auto_loan": {"years": 30, "risks": ["ssn", "bday", "bank_acct_num", "contact_info"]},
    "student_loan": {"years": 30, "risks": ["ssn", "bday", "bank_acct_num", "contact_info"]},
    "credit_report": {"years": 30, "risks": ["ssn", "bday", "contact_info"]},
    "pay_stub": {"years": 7, "risks": ["contact_info"]},
    "home_appraisal": {"years": 5, "risks": ["contact_info"]},
    # payments
    "wire_transfer": {"years": 7, "risks": ["bank_acct_num", "contact_info"]},
    "direct_deposit_form": {"years": 7, "risks": ["bank_acct_num", "contact_info"]},
    "automatic_payment_form": {"years": 7, "risks": ["bank_acct_num", "contact_info"]},
    "stop_payment_request": {"years": 5, "risks": ["bank_acct_num"]},
    # investments
    "brokerage_statement": {"years": 7, "risks": ["bank_acct_num", "contact_info"]},
    "trade_confirmation": {"years": 7, "risks": ["bank_acct_num"]},
    "retirement_plan": {"years": 40, "risks": ["ssn", "bday", "bank_acct_num", "contact_info"]},
    "beneficiary_form": {"years": 40, "risks": ["ssn", "bday", "contact_info"]},
    # tax
    "form_w9": {"years": 30, "risks": ["ssn", "contact_info"]},
    "form_w8ben": {"years": 30, "risks": ["govt_id", "bday", "contact_info"]},
    "form_1099_int": {"years": 30, "risks": ["ssn", "contact_info"]},
    "form_1099_div": {"years": 30, "risks": ["ssn", "contact_info"]},
    "form_1099_b": {"years": 30, "risks": ["ssn", "contact_info"]},
    "form_1099_r": {"years": 30, "risks": ["ssn", "contact_info"]},
    "form_1099_c": {"years": 30, "risks": ["ssn", "contact_info"]},
    "form_1098": {"years": 30, "risks": ["ssn", "contact_info"]},
    "form_1098_e": {"years": 30, "risks": ["ssn", "contact_info"]},
    "form_5498": {"years": 30, "risks": ["ssn", "contact_info"]},
    # compliance
    "id_verification": {"years": 50, "risks": ["govt_id", "biometric", "bday", "contact_info"]},
    "suspicious_activity_report": {"years": 30, "risks": ["ssn", "govt_id", "bank_acct_num", "bday", "contact_info"]},
    "large_cash_report": {"years": 30, "risks": ["ssn", "govt_id", "bank_acct_num", "bday", "contact_info"]},
    "audit_report": {"years": 7, "risks": []},
    "risk_assessment": {"years": 5, "risks": []},
    # fraud
    "fraud_report": {"years": 20, "risks": ["bank_acct_num", "cc", "contact_info"]},
    "identity_theft_claim": {"years": 30, "risks": ["ssn", "govt_id", "bday", "contact_info"]},
    "investigation_file": {"years": 30, "risks": ["ssn", "bank_acct_num", "bday", "contact_info"]},
    # legal
    "contract": {"years": 10, "risks": ["contact_info"]},
    "lawsuit": {"years": 20, "risks": ["contact_info"]},
    "subpoena": {"years": 10, "risks": ["bank_acct_num", "contact_info"]},
    "power_of_attorney": {"years": 30, "risks": ["govt_id", "bday", "contact_info"]},
    # it
    "biometric_login": {"years": 50, "risks": ["biometric"]},
    "access_log": {"years": 2, "risks": []},
    "database_backup": {"years": 50, "risks": ["ssn", "govt_id", "bank_acct_num", "cc", "bday", "contact_info"]},
    "security_incident": {"years": 10, "risks": []},
    # hr
    "job_application": {"years": 5, "risks": ["contact_info"]},
    "background_check": {"years": 30, "risks": ["ssn", "bday", "contact_info"]},
    "employee_record": {"years": 40, "risks": ["ssn", "govt_id", "bday", "contact_info"]},
    "payroll": {"years": 30, "risks": ["ssn", "bank_acct_num", "contact_info"]},
    "form_w2": {"years": 30, "risks": ["ssn", "contact_info"]},
    "form_w4": {"years": 30, "risks": ["ssn", "contact_info"]},
    # marketing
    "flyer": {"years": 0, "risks": []},
    "mailing_list": {"years": 3, "risks": ["contact_info"]},
    "customer_survey": {"years": 2, "risks": ["contact_info"]},
    "press_release": {"years": 0, "risks": []},
    # customer service
    "support_call": {"years": 5, "risks": ["contact_info"]},
    "complaint": {"years": 5, "risks": ["contact_info"]},
    "address_change": {"years": 5, "risks": ["bank_acct_num", "contact_info"]},
}
