-- The query the model wrote for each question. Asking again reuses the query and runs it on
-- today's data, so the answer stays current and the model's free quota lasts longer.
CREATE TABLE app.saved_question (
    key               text PRIMARY KEY,  -- covers the question, the model and its instructions
    question          text NOT NULL,
    sql               text,              -- missing when the data cannot answer the question
    note              text NOT NULL,
    asked_at          timestamptz NOT NULL DEFAULT now()
);
