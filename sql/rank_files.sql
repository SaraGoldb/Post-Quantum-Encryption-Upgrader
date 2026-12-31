-- Rank the riskiest files by the sum of its risk factor points
-- The points are two tables away from `files`: `files` links to `file_risk_factors` 
-- with file id, which links to `risk_factors` with risk factor name, which holds points

-- list the files with the highest risk score, one page at a time
-- only include files that still use RSA and have a future keep_until date
-- f, frf and rf are short names for the tables
select f.id, f.file_name, f.file_type, f.encryption_type, f.keep_until, f.customer_count, 
    sum(rf.points) + case 
        when f.customer_count >= 50000 then 4 
        when f.customer_count >= 10000 then 3
        when f.customer_count >= 1000 then 2
        when f.customer_count >= 100 then 1
        else 0 
    end as risk_score,
    -- list the risk factors in one line of text, most points first
    string_agg(rf.name, ', ' order by rf.points desc, rf.name) as risk_factors,
    -- how many files there are on all the pages together, but never more than riskiest_count
    least(count(*) over (), %(riskiest_count)s) as total
from files f
-- find each file's risk factors
join file_risk_factors frf on frf.file_id = f.id
-- look up how many points each one is worth
join risk_factors rf on rf.name = frf.risk_factor
-- only files that still use RSA
where f.encryption_type = 'RSA'
  -- and that still need to stay secret after today
  and f.keep_until > now()
-- make one row per file, so sum() adds up that file's points
group by f.id
-- highest score first, then latest keep_until date, then lowest id
order by risk_score desc, f.keep_until desc, f.id
-- show one page, stopping at riskiest_count, and skip the pages before it
limit least(%(page_size)s, greatest(%(riskiest_count)s - %(skip)s, 0)) offset %(skip)s;