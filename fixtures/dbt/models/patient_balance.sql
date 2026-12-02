{{ config(materialized='table') }}
select p.PatientId, p.FullName, b.Balance
from {{ source('clinic', 'Patient') }} p
left join {{ source('billing', 'Patient') }} b on b.Code = 'B-' || cast(p.PatientId as varchar(10))
