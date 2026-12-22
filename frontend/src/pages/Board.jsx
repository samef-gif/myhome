import { useEffect, useState } from 'react'
import { api } from '../api.js'
import PostForm from './PostForm.jsx'
import PostView from './PostView.jsx'

function PostList({ places, onOpen, onWrite }) {
  const [filter, setFilter] = useState({ q: '', sort: 'new', contentid: '', page: 1 })
  const [result, setResult] = useState(null)
  const change = (values) => setFilter((prev) => ({ ...prev, page: 1, ...values }))

  useEffect(() => {
    let ignore = false
    api(`/posts?${new URLSearchParams(filter)}`)
      .then((data) => !ignore && setResult(data))
      .catch((e) => !ignore && setResult({ error: e.message }))
    return () => {
      ignore = true
    }
  }, [filter])

  const pages = result?.total ? Math.ceil(result.total / result.page_size) : 1

  return (
    <div className="panel">
      <div className="row">
        <h2>익명 게시판</h2>
        <button type="button" className="primary push" onClick={() => onWrite('')}>
          글쓰기
        </button>
      </div>
      <div className="row">
        <input
          type="search"
          maxLength={50}
          placeholder="제목·본문 검색"
          aria-label="글 검색"
          value={filter.q}
          onChange={(e) => change({ q: e.target.value })}
        />
        <select aria-label="관광지" value={filter.contentid} onChange={(e) => change({ contentid: e.target.value })}>
          <option value="">모든 글</option>
          {places.map((p) => (
            <option key={p.contentid} value={p.contentid}>
              {p.title}
            </option>
          ))}
        </select>
        <select aria-label="정렬" value={filter.sort} onChange={(e) => change({ sort: e.target.value })}>
          <option value="new">최신순</option>
          <option value="likes">좋아요순</option>
        </select>
      </div>
      {!result && <p>불러오는 중이에요</p>}
      {result?.error && <p className="error">{result.error}</p>}
      {result?.items?.length === 0 && <p className="note">글이 없어요.</p>}
      <ul className="posts">
        {result?.items?.map((post) => (
          <li key={post.id}>
            <button type="button" onClick={() => onOpen(post.id)}>
              <strong>{post.title}</strong>
              <span className="meta">
                {post.place_title && `${post.place_title} · `}
                {post.nickname} · {new Date(post.created_at).toLocaleDateString('ko-KR')} · 좋아요 {post.like_count} · 댓글{' '}
                {post.comment_count}
                {post.image_count > 0 && ` · 사진 ${post.image_count}`}
              </span>
            </button>
          </li>
        ))}
      </ul>
      {pages > 1 && (
        <div className="row">
          <button type="button" className="ghost" disabled={filter.page <= 1} onClick={() => change({ page: filter.page - 1 })}>
            이전
          </button>
          <span>
            {filter.page} / {pages}
          </span>
          <button
            type="button"
            className="ghost"
            disabled={filter.page >= pages}
            onClick={() => change({ page: filter.page + 1 })}
          >
            다음
          </button>
        </div>
      )}
    </div>
  )
}

// view: { postId } 글 보기, { write: 관광지ID } 글쓰기, {} 목록
export default function Board({ places, view, setView }) {
  return (
    <main className="board">
      {view.postId ? (
        <PostView key={view.postId} id={view.postId} onBack={() => setView({})} />
      ) : view.write !== undefined ? (
        <PostForm
          places={places}
          contentid={view.write}
          onCancel={() => setView({})}
          onDone={(postId) => setView({ postId })}
        />
      ) : (
        <PostList places={places} onOpen={(postId) => setView({ postId })} onWrite={(write) => setView({ write })} />
      )}
    </main>
  )
}
