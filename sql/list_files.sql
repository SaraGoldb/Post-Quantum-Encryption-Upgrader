-- List the files one page at a time

-- leave out the locked keys, because nobody needs to read them here
select id, file_name, file_type, encryption_type, key_size, created_at, keep_until, upgraded_at, 
    count(*) over () as total
from files
-- filter options: if no type was chosen, keep every file; otherwise keep only that type
where (%(encryption_type)s::text is null or encryption_type = %(encryption_type)s)
    and (%(file_type)s::text is null or file_type = %(file_type)s)
-- always use the same order, so pages don't mix up files
order by id
-- show one page, and skip the pages before it
limit %(page_size)s offset %(skip)s;