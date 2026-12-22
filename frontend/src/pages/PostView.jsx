import { useCallback, useEffect, useState } from 'react'
import { api, visitorId } from '../api.js'
import PostForm from './PostForm.jsx'

const when = (text) => new Date(text).toLocaleString('ko-KR', { dateStyle: 'medium', timeStyle: 'short' })

export default function PostView({ id, onBack }) {
  const [post, setPost] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [editing, setEditing] = useState(false)
  // 비밀번호를 묻는 대상: 'post' 또는 댓글 ID
  const [deleting, setDeleting] = useState(null)

  const load = useCallback(
    () =>
      api(`/posts/${id}?visitor_id=${visitorId()}`)
        .then(setPost)
        .catch((e) => setError(e.message)),
    [id],
  )
  useEffect(() => {
    load()
  }, [load])

  const run = async (work) => {
    setMessage('')
    try {
      await work()
    } catch (e) {
      setMessage(e.message)
    }
  }

  const like = () =>
    run(async () => {
      const result = await api(`/posts/${id}/like`, { json: { visitor_id: visitorId() } })
      setPost((prev) => ({ ...prev, ...result }))
    })

  const report = (type, targetId) =>
    run(async () => {
      if (!window.confirm(type === 'comment' ? '이 댓글을 신고할까요?' : '이 글을 신고할까요?')) return
      const result = await api('/reports', { json: { target_type: type, target_id: targetId } })
      setMessage(result.already ? '이미 신고했어요.' : '신고했어요.')
      await load()
    })

  const remove = (event) => {
    event.preventDefault()
    const password = new FormData(event.target).get('password')
    run(async () => {
      if (deleting === 'post') {
        await api(`/posts/${id}/delete`, { json: { password } })
        onBack()
      } else {
        await api(`/comments/${deleting}/delete`, { json: { password } })
        setDeleting(null)
        await load()
      }
    })
  }

  const comment = (event) => {
    event.preventDefault()
    const form = event.target
    run(async () => {
      await api(`/posts/${id}/comments`, { json: Object.fromEntries(new FormData(form)) })
      form.reset()
      await load()
    })
  }

  const passwordForm = (
    <form className="row" onSubmit={remove}>
      <input name="password" type="password" required placeholder="비밀번호" aria-label="삭제 비밀번호" />
      <button type="submit" className="danger">
        삭제 확인
      </button>
      <button type="button" className="ghost" onClick={() => setDeleting(null)}>
        취소
      </button>
    </form>
  )

  if (error)
    return (
      <div className="panel">
        <p className="error">{error}</p>
        <button type="button" className="ghost" onClick={onBack}>
          목록으로
        </button>
      </div>
    )
  if (!post) return <p className="panel">불러오는 중이에요</p>
  if (editing)
    return (
      <PostForm
        post={post}
        onCancel={() => setEditing(false)}
        onDone={() => {
          setEditing(false)
          load()
        }}
      />
    )

  return (
    <article className="panel">
      <button type="button" className="link" onClick={onBack}>
        ← 목록으로
      </button>
      {post.place_title && <p className="meta">{post.place_title}</p>}
      <h2>{post.title}</h2>
      <p className="meta">
        {post.nickname} · {when(post.created_at)}
        {post.updated_at && ' · 수정됨'}
      </p>
      <p className="text">{post.body}</p>
      {post.images.map((src) => (
        <img key={src} className="photo" src={src} alt="첨부 사진" />
      ))}
      <div className="row">
        <button type="button" className="favbtn like" aria-pressed={post.liked} onClick={like}>
          좋아요 {post.like_count}
        </button>
        <button type="button" className="ghost" onClick={() => setEditing(true)}>
          수정
        </button>
        <button type="button" className="ghost" onClick={() => setDeleting('post')}>
          삭제
        </button>
        <button type="button" className="ghost" onClick={() => report('post', post.id)}>
          신고
        </button>
      </div>
      {deleting === 'post' && passwordForm}
      {message && (
        <p className="error" role="status">
          {message}
        </p>
      )}

      <h3>댓글 {post.comments.length}</h3>
      <ul className="comments">
        {post.comments.map((c) => (
          <li key={c.id}>
            <p className="meta">
              {c.nickname} · {when(c.created_at)}
              <button type="button" className="link" onClick={() => setDeleting(c.id)}>
                삭제
              </button>
              <button type="button" className="link" onClick={() => report('comment', c.id)}>
                신고
              </button>
            </p>
            <p className="text">{c.body}</p>
            {deleting === c.id && passwordForm}
          </li>
        ))}
      </ul>
      <form className="form" onSubmit={comment}>
        <div className="row">
          <input name="nickname" maxLength={20} placeholder="닉네임 (익명)" aria-label="닉네임" />
          <input
            name="password"
            type="password"
            required
            minLength={4}
            maxLength={72}
            placeholder="비밀번호 (4자 이상)"
            aria-label="댓글 비밀번호"
          />
        </div>
        <textarea name="body" required maxLength={500} rows={3} placeholder="댓글" aria-label="댓글 내용" />
        <button type="submit" className="primary">
          댓글 달기
        </button>
      </form>
    </article>
  )
}
