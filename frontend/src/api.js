// 백엔드(FastAPI) 호출. 실패하면 서버가 보낸 안내 문장을 담아 던집니다.
export async function api(path, { json, ...options } = {}) {
  if (json) {
    options.headers = { 'Content-Type': 'application/json' }
    options.body = JSON.stringify(json)
    options.method ??= 'POST'
  }
  let res
  try {
    res = await fetch(`/api${path}`, options)
  } catch {
    throw new Error('백엔드 서버에 연결하지 못했어요.')
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) throw new Error(data?.detail ?? '백엔드 서버가 켜져 있는지 확인해 주세요.')
  return data
}

// 좋아요를 브라우저마다 한 번만 세기 위한 ID
export function visitorId() {
  const key = 'weekend-visitor'
  let id = localStorage.getItem(key)
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem(key, id)
  }
  return id
}
