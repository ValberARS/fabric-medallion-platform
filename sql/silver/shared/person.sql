-- Silver shared.person: one row per person (customer, employee, sales person, vendor or store contact)
-- Contact/demographics XML stays in Bronze: personal data not needed downstream (data minimization)
-- key: person_id
SELECT
    CAST(BusinessEntityID AS BIGINT)                      AS person_id,
    NULLIF(TRIM(PersonType), '')                          AS person_type_code,
    CASE TRIM(PersonType) WHEN 'IN' THEN 'Individual customer' WHEN 'SC' THEN 'Store contact' WHEN 'SP' THEN 'Sales person'
                          WHEN 'EM' THEN 'Employee' WHEN 'VC' THEN 'Vendor contact' WHEN 'GC' THEN 'General contact' END AS person_type_name,
    NULLIF(TRIM(Title), '')                               AS title_name,
    NULLIF(TRIM(FirstName), '')                           AS first_name,
    NULLIF(TRIM(MiddleName), '')                          AS middle_name,
    NULLIF(TRIM(LastName), '')                            AS last_name,
    NULLIF(TRIM(Suffix), '')                              AS suffix_name,
    CONCAT_WS(' ', NULLIF(TRIM(FirstName), ''), NULLIF(TRIM(LastName), '')) AS full_name,
    CAST(EmailPromotion AS INT)                           AS email_promotion_code,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.person
