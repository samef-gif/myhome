import { useEffect, useMemo, useState } from 'react'
import { AREA, CATEGORIES, PALETTE, cleanText, normalize, toItems } from './tour.js'
import './App.css'

const FAV_KEY = 'weekend-favs-tour'
const regionNames = ['전체', ...Object.values(AREA)]

function loadFavs() {
  try {
    const saved = JSON.parse(localStorage.getItem(FAV_KEY))
    return Array.isArray(saved) ? saved : []
  } catch {
    return []
  }
}

// 사진이 없거나 불러오지 못하면 분류 색을 입힌 풍경 그림을 보여 줍니다.
function Plate({ place, large = false, onBroken, broken }) {
  const photo = place.firstimage && !broken
  const [sky, sun, far, near] = PALETTE[place.contenttypeid] ?? PALETTE[12]
  return (
    <div className={large ? 'plate large' : 'plate'}>
      {photo ? (
        <img src={place.firstimage} alt="" onError={() => onBroken(place.contentid)} />
      ) : (
        <svg viewBox="0 0 320 150" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          <rect width="320" height="150" fill={sky} />
          <circle cx="252" cy="42" r="20" fill={sun} />
          <path d="M0 110 C60 70 110 70 170 100 S270 90 320 80 V150 H0Z" fill={far} />
          <path d="M0 130 C70 105 150 120 220 112 S300 118 320 112 V150 H0Z" fill={near} />
        </svg>
      )}
      <span className="tag">{place.cat}</span>
    </div>
  )
}

function Heart({ on }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width="24"
      height="24"
      aria-hidden="true"
      fill={on ? '#D63A55' : 'none'}
      stroke="#D63A55"
      strokeWidth="2"
    >
      <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z" />
    </svg>
  )
}

function Options({ items, value, counts, onPick }) {
  return (
    <div className="opts">
      {items.map((name) => (
        <button
          key={name}
          type="button"
          className="opt"
          aria-pressed={value === name}
          onClick={() => onPick(name)}
        >
          <span>{name}</span>
          <span className="n">{counts[name]}</span>
        </button>
      ))}
    </div>
  )
}

function countBy(items, key, names) {
  const counts = {}
  for (const name of names) {
    counts[name] = name === '전체' ? items.length : items.filter((p) => p[key] === name).length
  }
  return counts
}

export default function App() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    fetch('/api/places')
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(res.status))))
      .then((json) => {
        if (!ignore) setData({ source: json.source, places: toItems(json).map(normalize) })
      })
      .catch(() => {
        if (!ignore) setError(true)
      })
    return () => {
      ignore = true
    }
  }, [attempt])

  if (data) return <Explorer places={data.places} source={data.source} />

  return (
    <div className="empty" role="status">
      <p className="t">{error ? '관광지를 불러오지 못했어요' : '관광지를 불러오는 중이에요'}</p>
      {error && (
        <>
          <p className="s">백엔드 서버가 켜져 있는지 확인해 주세요.</p>
          <button
            type="button"
            className="primary"
            onClick={() => {
              setError(false)
              setAttempt((n) => n + 1)
            }}
          >
            다시 시도
          </button>
        </>
      )}
    </div>
  )
}

function Explorer({ places, source }) {
  const [region, setRegion] = useState('전체')
  const [cat, setCat] = useState('전체')
  const [query, setQuery] = useState('')
  const [favOnly, setFavOnly] = useState(false)
  const [selectedId, setSelectedId] = useState(places[0]?.contentid)
  const [favs, setFavs] = useState(loadFavs)
  const [broken, setBroken] = useState({})
  const [overviews, setOverviews] = useState({})

  useEffect(() => {
    localStorage.setItem(FAV_KEY, JSON.stringify(favs))
  }, [favs])

  const toggleFav = (id) =>
    setFavs((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  const markBroken = (id) => setBroken((prev) => ({ ...prev, [id]: true }))

  const reset = () => {
    setRegion('전체')
    setCat('전체')
    setQuery('')
    setFavOnly(false)
  }

  const filtered = useMemo(() => {
    const kw = query.trim()
    return places.filter(
      (p) =>
        (region === '전체' || p.region === region) &&
        (cat === '전체' || p.cat === cat) &&
        (!kw || (p.title + p.overview + p.addr1 + p.region + p.cat).includes(kw)) &&
        (!favOnly || favs.includes(p.contentid)),
    )
  }, [places, region, cat, query, favOnly, favs])

  const regionCounts = useMemo(() => countBy(places, 'region', regionNames), [places])
  const catCounts = useMemo(() => countBy(places, 'cat', CATEGORIES), [places])
  // 필터로 목록에서 빠진 곳은 상세에 남기지 않고, 목록의 첫 곳을 대신 보여 줍니다.
  const selected = filtered.find((p) => p.contentid === selectedId) ?? filtered[0]
  // 지금 목록에 있는 찜만 셉니다.
  const favCount = places.filter((p) => favs.includes(p.contentid)).length

  // 설명은 목록에 없어서 상세를 열 때 받아 옵니다.
  const selectedKey = selected?.contentid
  const needsOverview = selected && !selected.overview && overviews[selectedKey] === undefined
  useEffect(() => {
    if (!needsOverview) return
    fetch(`/api/places/${encodeURIComponent(selectedKey)}`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(res.status))))
      .then((json) => setOverviews((prev) => ({ ...prev, [selectedKey]: cleanText(json.overview) })))
      .catch(() => setOverviews((prev) => ({ ...prev, [selectedKey]: '' })))
  }, [selectedKey, needsOverview])

  return (
    <>
      <header className="bar">
        <div className="bar-inner">
          <h1 className="brand">주말 여행지</h1>
          <div className="search">
            <label htmlFor="q" className="sr-only">
              관광지 이름이나 키워드
            </label>
            <input
              id="q"
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="관광지 이름이나 키워드로 찾기  (예: 시장, 박물관)"
              autoComplete="off"
            />
          </div>
          <p className="bar-note">
            찜한 곳 <strong>{favCount}</strong>
          </p>
        </div>
      </header>

      <main className="shell">
        <nav className="side" aria-label="필터">
          <div className="group">
            <h2>지역</h2>
            <Options items={regionNames} value={region} counts={regionCounts} onPick={setRegion} />
          </div>
          <div className="group">
            <h2>분류</h2>
            <Options items={CATEGORIES} value={cat} counts={catCounts} onPick={setCat} />
          </div>
          <button
            type="button"
            className="favtoggle"
            aria-pressed={favOnly}
            onClick={() => setFavOnly((v) => !v)}
          >
            찜한 곳만 보기 ({favCount})
          </button>
        </nav>

        <section aria-label="관광지 목록">
          <div className="head">
            <p aria-live="polite">
              총 <strong>{filtered.length}</strong>곳
            </p>
          </div>
          {filtered.length === 0 ? (
            <div className="empty">
              <p className="t">결과가 없어요</p>
              <p className="s">검색어나 필터를 바꿔 보세요.</p>
              <button type="button" className="primary" onClick={reset}>
                필터 초기화
              </button>
            </div>
          ) : (
            <div className="grid">
              {filtered.map((p) => {
                const fav = favs.includes(p.contentid)
                return (
                  <article
                    key={p.contentid}
                    className={p.contentid === selected?.contentid ? 'card sel' : 'card'}
                  >
                    <button
                      type="button"
                      className="open"
                      aria-label={`${p.title} 상세 보기`}
                      onClick={() => setSelectedId(p.contentid)}
                    >
                      <Plate place={p} broken={broken[p.contentid]} onBroken={markBroken} />
                      <div className="body">
                        <p className="meta">
                          {p.region} · {p.cat}
                        </p>
                        <h3>{p.title}</h3>
                        <p className="sum">{p.overview || p.addr1}</p>
                      </div>
                    </button>
                    <button
                      type="button"
                      className="heart"
                      aria-pressed={fav}
                      aria-label={`${p.title} ${fav ? '찜 해제' : '찜하기'}`}
                      onClick={() => toggleFav(p.contentid)}
                    >
                      <Heart on={fav} />
                    </button>
                  </article>
                )
              })}
            </div>
          )}
        </section>

        <aside className="detail" aria-label="상세 보기">
          {selected && (
            <div className="box">
              <Plate
                place={selected}
                large
                broken={broken[selected.contentid]}
                onBroken={markBroken}
              />
              <div className="dbody">
                <div>
                  <p className="meta">
                    {selected.region} · {selected.cat}
                  </p>
                  <h2>{selected.title}</h2>
                </div>
                <p>
                  {selected.overview ||
                    (overviews[selectedKey] ?? '설명을 불러오는 중이에요') ||
                    '설명 정보 없음'}
                </p>
                <dl>
                  <dt>주소</dt>
                  <dd>{selected.addr1}</dd>
                  <dt>전화</dt>
                  <dd className={selected.tel ? undefined : 'dim'}>
                    {selected.tel || '전화번호 정보 없음'}
                  </dd>
                </dl>
                <button
                  type="button"
                  className="favbtn"
                  aria-pressed={favs.includes(selected.contentid)}
                  onClick={() => toggleFav(selected.contentid)}
                >
                  {favs.includes(selected.contentid) ? '찜 해제' : '찜하기'}
                </button>
                <p className="note">
                  {source === 'tourapi'
                    ? '출처: 한국관광공사 관광정보 서비스'
                    : '가상 데이터입니다. 백엔드에 인증키를 넣으면 실제 정보로 바뀝니다.'}
                </p>
              </div>
            </div>
          )}
        </aside>
      </main>
    </>
  )
}
