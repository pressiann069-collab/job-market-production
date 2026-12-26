-- the reference list has every known skill; the data adds how often each one appears
SELECT
    skill_id,
    display_name,
    category,
    subcategory,
    COALESCE(postings_with_skill, 0) AS postings_with_skill
FROM {{ source('jobs', 'raw_skill_categories') }}
LEFT JOIN {{ ref('int_skill_observations') }} USING (skill_id)
