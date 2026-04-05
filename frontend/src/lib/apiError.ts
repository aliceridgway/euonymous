export type DomainErrorBody = {
  detail: string
  code?: string
}

export async function readDomainError(res: Response): Promise<DomainErrorBody | null> {
  const j: unknown = await res.json().catch(() => null)
  if (
    j &&
    typeof j === 'object' &&
    'detail' in j &&
    typeof (j as DomainErrorBody).detail === 'string'
  ) {
    return j as DomainErrorBody
  }
  return null
}

export async function errorMessageFromResponse(res: Response): Promise<string> {
  const d = await readDomainError(res)
  if (d) return d.detail
  return res.statusText || 'Request failed'
}
