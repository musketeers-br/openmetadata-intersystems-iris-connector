{{ config(materialized='view') }}
select distinct p.PatientId, p.FullName
from {{ source('clinic', 'Patient') }} p
join {{ source('clinic', 'Encounter') }} e on e.PatientId = p.PatientId
where e.Active = 1
