-- List the most recent upgrades

-- u and f are short names for the tables
select u.id, u.file_id, f.file_name, u.old_key_size, u.upgraded_at,
    count(*) over () as total
from upgrades u
-- find the name of each upgraded file
join files f on f.id = u.file_id
-- newest first
order by u.upgraded_at desc, u.id desc
-- show one page, and skip the pages before it
limit %(page_size)s offset %(skip)s;