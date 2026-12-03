create table if not exists tuition_rates (
    course_id text not null,

    semester text not null,

    price_per_credit integer not null
        check (
            typeof(price_per_credit) = 'integer'
            and price_per_credit > 0
        ),

    currency text not null default 'VND'
        check (currency = 'VND'),

    primary key (course_id, semester)
);