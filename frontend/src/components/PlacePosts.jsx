import { useEffect, useState } from 'react'
import { api } from '../api.js'

// 관광지 상세에 보여 주는 "이곳의 글"
export default function PlacePosts({ contentid, onOpen, onWrite }) {
  const [result, setResult] = useState({ items: [] })

  useEffect(() => {
    let ignore = false
    api(`/posts?contentid=${encodeURIComponent(contentid)}`)
      .then((data) => !ignore && setResult(data))
      .catch((e) => !ignore && setResult({ items: [], error: e.message }))
    return () => {
      ignore = true
    }
  }, [contentid])

  return (
    <section className="placeposts">
      <h3>이곳의 글</h3>
      {result.error ? (
        <p className="note">{result.error}</p>
      ) : (
        <>
          {result.items.length === 0 && <p className="note">아직 글이 없어요.</p>}
          {result.items.slice(0, 3).map((post) => (
            <button key={post.id} type="button" className="link" onClick={() => onOpen(post.id)}>
              {post.title}
            </button>
          ))}
          <button type="button" className="ghost" onClick={() => onWrite(contentid)}>
            후기 쓰기
          </button>
        </>
      )}
    </section>
  )
}
