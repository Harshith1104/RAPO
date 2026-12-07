CREATE TABLE observations (
    session date PRIMARY KEY,
    report jsonb NOT NULL
);
CREATE TABLE exchange_closes (
    session date PRIMARY KEY,
    report jsonb NOT NULL
);
