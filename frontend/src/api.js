const API_URL = '/api/v1'

export function messageFrom(error) {
  return error instanceof Error ? error.message : 'A apărut o eroare neașteptată.'
}

export async function requestJson(path) {
  const response = await fetch(`${API_URL}${path}`, { credentials: 'same-origin' })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(body?.detail || 'Datele nu au putut fi încărcate.')
  }
  return response.json()
}

export async function categoriesRequest(path, options = {}) {
  const response = await fetch(`/api/categorii${path}`, {
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(body?.detail || 'Operația nu a putut fi finalizată.')
  }
  return response.status === 204 ? null : response.json()
}
