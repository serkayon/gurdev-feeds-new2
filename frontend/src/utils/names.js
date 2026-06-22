export const compareNames = (left, right) =>
  String(left ?? '').localeCompare(String(right ?? ''))

export const formatRmLabel = (name, maxLength = 25) => {
  const value = String(name ?? '').trim()
  if (!value) return 'Unnamed'
  return value.length > maxLength ? `${value.slice(0, maxLength)}...` : value
}

export const normalizeRmTypes = (items) =>
  (Array.isArray(items) ? items : []).filter((item) => String(item?.name ?? '').trim())

export const formatRmSlotLabel = (rno) => {
  const match = String(rno ?? '').trim().match(/^rm(\d+)$/i)
  if (!match) return String(rno ?? '').trim() || 'Raw Material'
  return ` ${Number(match[1])}`
}

export const rmSlotNumber = (rno) => {
  const match = String(rno ?? '').trim().match(/^rm(\d+)$/i)
  return match ? Number(match[1]) : Number.MAX_SAFE_INTEGER
}
