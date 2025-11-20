### To run
`docker compose up --build --force-recreate`

Sample insert into `source-db`

```
docker-compose exec -T source-db psql -U source_user -d source_db <<EOF
INSERT INTO test_observation_report 
    (
        title, 
        reporter, 
        system_id, 
        description, 
        lifecycle_state, 
        report_type,
        affected_platforms,
        sub_system,
        environment,
        affected_baseline,
        mission_readiness_safety_impact
    ) 
VALUES 
    (
        'Complete Record Test', 
        'M. Ljung', 
        'SYS-009', 
        'This record contains data for all required fields.', 
        'SUBMITTED', 
        'PLANNED',
        'Platform A, Platform C',
        'Navigation',
        'Staging Environment',
        'BL-2025.Q4',
        'Low: No immediate impact on mission readiness or safety.'
    );
EOF
```