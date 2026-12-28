import { type FormEvent, useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import type { Answer } from '../api/types'
import { useAnswer } from '../api/queries'
import { Loaded } from '../components/Loaded'
import { columnLabel, formatCell } from '../format'

const EXAMPLES = [
  'Which grounded aircraft could be fixed with parts we already have?',
  'What are the top 5 parts by hours lost?',
  'Which 5 aircraft are closest to their next 100 hour inspection?',
  'Which mechanic closes repairs the fastest?',
]

/** The question lives in the address, so an answer can be shared and the back button works. */
export function AskPage() {
  const [params, setParams] = useSearchParams()
  const question = params.get('q')?.trim() ?? ''
  return (
    <>
      <title>Ask | Readiness</title>
      <div className="headline">
        <h1>Ask the records</h1>
      </div>
      <p className="lede">
        A language model turns your question into a database query. The numbers come from the
        database, and you can read the query.
      </p>
      <AskForm key={question} question={question} onAsk={(q) => setParams({ q })} />
      {question ? (
        <AnswerTo question={question} />
      ) : (
        <section>
          <h2>Try one of these</h2>
          <ul className="examples">
            {EXAMPLES.map((example) => (
              <li key={example}>
                <button className="link" onClick={() => setParams({ q: example })}>
                  {example}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  )
}

function AskForm(props: { question: string; onAsk: (question: string) => void }) {
  const [text, setText] = useState(props.question)
  const submit = (event: FormEvent) => {
    event.preventDefault()
    props.onAsk(text.trim())
  }
  return (
    <form className="ask" onSubmit={submit}>
      <label htmlFor="question">Your question</label>
      <input
        id="question"
        value={text}
        onChange={(event) => setText(event.target.value)}
        minLength={3}
        maxLength={300}
        required
        autoComplete="off"
      />
      <button>Ask</button>
    </form>
  )
}

function AnswerTo({ question }: { question: string }) {
  return (
    <section aria-live="polite">
      <h2>{question}</h2>
      <Loaded query={useAnswer(question)}>{(answer) => <Result {...answer} />}</Loaded>
    </section>
  )
}

function Result({ note, sql, columns, rows, truncated }: Answer) {
  if (sql === null) {
    return (
      <div className="notice">
        <p>
          <b>The records cannot answer this.</b> {note}
        </p>
      </div>
    )
  }
  return (
    <>
      <p>{note}</p>
      {rows.length === 0 ? (
        <p className="empty">Nothing in the records matches.</p>
      ) : rows.length === 1 && columns.length === 1 ? (
        <p className="single"><Cell value={rows[0][0]} column={columns[0]} /></p>
      ) : (
        <ResultTable columns={columns} rows={rows} />
      )}
      {truncated && <p className="quiet">Only the first {rows.length} rows are shown.</p>}
      <details>
        <summary>Show the query</summary>
        <pre>{sql}</pre>
      </details>
    </>
  )
}

function ResultTable({ columns, rows }: Pick<Answer, 'columns' | 'rows'>) {
  const isNumber = columns.map((_, i) => rows.every((row) => row[i] === null || typeof row[i] === 'number'))
  // One fraction in a column gives every number in it a decimal, so the digits line up.
  const hasFraction = columns.map((_, i) =>
    rows.some((row) => typeof row[i] === 'number' && !Number.isInteger(row[i])),
  )
  return (
    <table className="wide">
      <thead>
        <tr>
          {columns.map((column, i) => (
            <th key={i} className={isNumber[i] ? 'number' : undefined}>
              {columnLabel(column)}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, r) => (
          <tr key={r}>
            {row.map((value, i) => (
              <td key={i} className={isNumber[i] ? 'number' : undefined}>
                <Cell value={value} column={columns[i]} decimal={hasFraction[i]} />
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function Cell(props: { value: Answer['rows'][number][number]; column: string; decimal?: boolean }) {
  const text = formatCell(props.value, props.column, props.decimal)
  return /^RD-\d+$/.test(text) ? <Link to={`/aircraft/${text}`}>{text}</Link> : text
}
