import { useState } from 'react'
import { api } from '../api.js'

// 새 글 쓰기와 수정에 함께 씁니다. post가 있으면 수정입니다.
export default function PostForm({ post, places, contentid = '', onDone, onCancel }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    const form = new FormData(event.target)
    const files = form.getAll('files').filter((f) => f.size)
    if (files.length > 3) return setError('사진은 3장까지예요.')
    if (files.some((f) => f.size > 5 * 1024 * 1024)) return setError('사진은 한 장에 5MB까지예요.')
    setBusy(true)
    setError('')
    try {
      if (post) {
        const json = Object.fromEntries(form)
        await api(`/posts/${post.id}`, { method: 'PATCH', json })
        onDone(post.id)
      } else {
        const created = await api('/posts', { method: 'POST', body: form })
        onDone(created.id)
      }
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <form className="panel form" onSubmit={submit}>
      <h2>{post ? '글 수정' : '새 글'}</h2>
      {!post && (
        <label>
          관광지 (선택)
          <select name="contentid" defaultValue={contentid}>
            <option value="">자유 글</option>
            {places.map((p) => (
              <option key={p.contentid} value={p.contentid}>
                {p.title} ({p.region})
              </option>
            ))}
          </select>
        </label>
      )}
      <label>
        닉네임
        <input name="nickname" maxLength={20} placeholder="익명" defaultValue={post?.nickname} />
      </label>
      <label>
        제목
        <input name="title" required maxLength={100} defaultValue={post?.title} />
      </label>
      <label>
        본문
        <textarea name="body" required maxLength={2000} rows={10} defaultValue={post?.body} />
      </label>
      {!post && (
        <label>
          사진 (JPG·PNG·WEBP, 3장까지, 장당 5MB)
          <input name="files" type="file" multiple accept="image/jpeg,image/png,image/webp" />
        </label>
      )}
      <label>
        {post ? '글 비밀번호' : '비밀번호 (4자 이상, 수정·삭제에 필요)'}
        <input name="password" type="password" required minLength={post ? 1 : 4} maxLength={72} />
      </label>
      {!post && <p className="meta">이름·연락처 같은 개인정보는 쓰지 마세요. 규칙은 위쪽 &lsquo;이용 안내&rsquo;에 있어요.</p>}
      {error && <p className="error">{error}</p>}
      <div className="row">
        <button type="submit" className="primary" disabled={busy}>
          {busy ? '저장 중' : '저장'}
        </button>
        <button type="button" className="ghost" onClick={onCancel}>
          취소
        </button>
      </div>
    </form>
  )
}
