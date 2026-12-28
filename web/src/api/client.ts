// The only file that calls fetch.

export class ApiError extends Error {}

export async function get<T>(path: string): Promise<T> {
  return (await request(path)).json()
}

export async function post(path: string, body?: unknown): Promise<void> {
  await send(path, body)
}

/** A question goes in a POST body, but it only reads, so its answer comes back. */
export async function postForAnswer<T>(path: string, body: unknown): Promise<T> {
  return (await send(path, body)).json()
}

function send(path: string, body?: unknown): Promise<Response> {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
}

async function request(path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(`/api${path}`, init).catch(() => {
    throw new ApiError('The server did not answer. Check your connection and try again.')
  })
  if (!response.ok) throw new ApiError(await readProblem(response))
  return response
}

/** The API explains refusals in plain words in `detail`. Anything else gets a general message. */
async function readProblem(response: Response): Promise<string> {
  const body: unknown = await response.json().catch(() => null)
  if (body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string') {
    return body.detail
  }
  return 'The server could not do that. Try again in a moment.'
}
