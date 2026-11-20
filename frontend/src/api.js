const PUBLIC_API_URL = '/api/v1'

function messageFromResponse(body, fallback) {
  return body?.detail || fallback
}

export async function requestPublicApi(path) {
  const response = await fetch(`${PUBLIC_API_URL}${path}`, { credentials: 'same-origin' })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(messageFromResponse(body, 'Datele nu au putut fi încărcate.'))
  }
  return response.json()
}

export async function requestCategories(path, options = {}) {
  const response = await fetch(`/api/categorii${path}`, {
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(messageFromResponse(body, 'Operația nu a putut fi finalizată.'))
  }
  return response.status === 204 ? null : response.json()
}

export function messageFrom(error) {
  return error instanceof Error ? error.message : 'A apărut o eroare neașteptată.'
}
