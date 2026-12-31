-- how much of each department's files have been upgraded to ML-KEM

-- count the total and upgraded files in each department
with counts as (
  select ft.department,
    -- all files in the department
    count(*) as total,
    -- only the files that use ML-KEM
    count(*) filter (where f.encryption_type = 'ML-KEM') as upgraded
  from files f
  -- find the department that owns each file's type
  join file_types ft on ft.name = f.file_type
  -- one row per department
  group by ft.department
)
-- turn those counts into a percent
select department, total, upgraded,
  -- upgraded / total, as a percent with 1 decimal
  round(100.0 * upgraded / total, 1) as percent_upgraded
from counts
-- least upgraded first, then by name, so ties stay in the same order
order by percent_upgraded, department;