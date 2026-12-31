-- The table that stores every transaction. One row = one line from a bank CSV.

CREATE TABLE IF NOT EXISTS transactions (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account     TEXT NOT NULL,           -- the label you typed, such as chase
    date        DATE NOT NULL,
    description TEXT NOT NULL,
    category    TEXT NOT NULL,
    kind        TEXT NOT NULL CHECK (kind IN ('purchase', 'refund', 'transfer')),
    amount      NUMERIC(10, 2) NOT NULL, -- exact cents; money out is negative

    -- Two identical coffees on one day are copy 1 and copy 2, so both are saved.
    -- Uploading the same file again gives the same copy numbers, so the rows
    -- match ones we already have and UNIQUE won't let them in twice.
    copy_number INTEGER NOT NULL,
    UNIQUE (account, date, description, amount, copy_number)
);
