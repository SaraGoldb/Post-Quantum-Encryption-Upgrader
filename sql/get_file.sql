-- Get one file's details

-- leave out the locked keys, because nobody needs to read them here
select id, file_name, file_type, encryption_type, key_size,
    customer_count, keep_until, upgraded_at
from files
where id = %(file_id)s;