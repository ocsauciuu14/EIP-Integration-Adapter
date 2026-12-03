insert into tuition_rates (
    course_id,
    semester,
    price_per_credit,
    currency
)
values
    ('INT1306', '2026-1', 500000, 'VND'),
    ('INT1358', '2026-1', 550000, 'VND'),
    ('INT1332', '2026-1', 600000, 'VND'),
    ('INT1319', '2026-1', 450000, 'VND'),
    ('INT1306', '2026-2', 520000, 'VND')
on conflict (course_id, semester)
do nothing;