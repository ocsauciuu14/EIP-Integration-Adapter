create table if not exists transactions (
    transaction_id integer primary key autoincrement,

    registration_id text not null unique,

    student_id text not null,

    course_id text not null,

    credits integer not null
        check (
            typeof(credits) = 'integer'
            and credits > 0
        ),

    semester text not null,

    price_per_credit integer not null
        check (
            typeof(price_per_credit) = 'integer'
            and price_per_credit > 0
        ),

    tuition_amount integer not null
        check (
            typeof(tuition_amount) = 'integer'
            and tuition_amount > 0
        ),

    currency text not null default 'VND'
        check (currency = 'VND'),

    created_at text not null default (
        strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    ),

    check (
        tuition_amount = credits * price_per_credit
    )
);