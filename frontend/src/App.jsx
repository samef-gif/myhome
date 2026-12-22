import { useEffect, useState } from 'react'
import { api } from './api.js'
import { normalize, toItems } from './lib/tour.js'
import Board from './pages/Board.jsx'
import Explore from './pages/Explore.jsx'
import Guide from './pages/Guide.jsx'
import './App.css'

const FAV_KEY = 'weekend-favs-tour'

function loadFavs() {
  try {
    const saved = JSON.parse(localStorage.getItem(FAV_KEY))
    return Array.isArray(saved) ? saved : []
  } catch {
    return []
  }
}

export default function App() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [page, setPage] = useState('explore')
  const [boardView, setBoardView] = useState({})
  const [query, setQuery] = useState('')
  const [favs, setFavs] = useState(loadFavs)

  useEffect(() => {
    localStorage.setItem(FAV_KEY, JSON.stringify(favs))
  }, [favs])

  useEffect(() => {
    let ignore = false
    api('/places')
      .then((json) => {
        if (!ignore) setData({ source: json.source, places: toItems(json).map(normalize) })
      })
      .catch((e) => !ignore && setError(e.message))
    return () => {
      ignore = true
    }
  }, [attempt])

  if (!data)
    return (
      <div className="empty" role="status">
        <p className="t">{error ? '관광지를 불러오지 못했어요' : '관광지를 불러오는 중이에요'}</p>
        {error && (
          <>
            <p className="s">{error}</p>
            <button
              type="button"
              className="primary"
              onClick={() => {
                setError('')
                setAttempt((n) => n + 1)
              }}
            >
              다시 시도
            </button>
          </>
        )}
      </div>
    )

  const toggleFav = (id) => setFavs((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  const openBoard = (view) => {
    setBoardView(view)
    setPage('board')
  }

  return (
    <>
      <header className="bar">
        <div className="bar-inner">
          <h1 className="brand">주말 여행지</h1>
          <nav className="tabs" aria-label="화면">
            <button type="button" aria-current={page === 'explore'} onClick={() => setPage('explore')}>
              여행지
            </button>
            <button type="button" aria-current={page === 'board'} onClick={() => openBoard({})}>
              게시판
            </button>
            <button type="button" aria-current={page === 'guide'} onClick={() => setPage('guide')}>
              이용 안내
            </button>
          </nav>
          <div className="search">
            {page === 'explore' && (
              <input
                type="search"
                aria-label="관광지 이름이나 키워드"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="관광지 이름이나 키워드로 찾기  (예: 시장, 박물관)"
                autoComplete="off"
              />
            )}
          </div>
          <p className="bar-note">
            찜한 곳 <strong>{data.places.filter((p) => favs.includes(p.contentid)).length}</strong>
          </p>
        </div>
      </header>

      {/* 게시판을 다녀와도 필터가 남도록 숨기기만 합니다. */}
      <div hidden={page !== 'explore'}>
        <Explore
          places={data.places}
          source={data.source}
          query={query}
          resetQuery={() => setQuery('')}
          favs={favs}
          toggleFav={toggleFav}
          onOpenPost={(postId) => openBoard({ postId })}
          onWrite={(write) => openBoard({ write })}
        />
      </div>
      {page === 'board' && <Board places={data.places} view={boardView} setView={setBoardView} />}
      {page === 'guide' && <Guide />}
    </>
  )
}
