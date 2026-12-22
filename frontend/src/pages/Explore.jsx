import { useEffect, useMemo, useState } from 'react'
import { api } from '../api.js'
import Heart from '../components/Heart.jsx'
import Options from '../components/Options.jsx'
import PlacePosts from '../components/PlacePosts.jsx'
import Plate from '../components/Plate.jsx'
import { AREA, CATEGORIES, cleanText } from '../lib/tour.js'

const regionNames = ['전체', ...Object.values(AREA)]
const PAGE = 60

function countBy(items, key, names) {
  const counts = {}
  for (const name of names) {
    counts[name] = name === '전체' ? items.length : items.filter((p) => p[key] === name).length
  }
  return counts
}

export default function Explore({ places, source, query, resetQuery, favs, toggleFav, onOpenPost, onWrite }) {
  const [region, setRegion] = useState('전체')
  const [cat, setCat] = useState('전체')
  const [favOnly, setFavOnly] = useState(false)
  const [selectedId, setSelectedId] = useState(places[0]?.contentid)
  const [limit, setLimit] = useState(PAGE)
  const [broken, setBroken] = useState({})
  const [overviews, setOverviews] = useState({})

  const markBroken = (id) => setBroken((prev) => ({ ...prev, [id]: true }))
  const reset = () => {
    setRegion('전체')
    setCat('전체')
    setFavOnly(false)
    resetQuery()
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

  // 설명은 목록에 없으면 상세를 열 때 받아 옵니다.
  const selectedKey = selected?.contentid
  const needsOverview = selected && !selected.overview && overviews[selectedKey] === undefined
  useEffect(() => {
    if (!needsOverview) return
    api(`/places/${encodeURIComponent(selectedKey)}`)
      .then((json) => setOverviews((prev) => ({ ...prev, [selectedKey]: cleanText(json.overview) })))
      .catch(() => setOverviews((prev) => ({ ...prev, [selectedKey]: '' })))
  }, [selectedKey, needsOverview])

  return (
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
        <button type="button" className="favtoggle" aria-pressed={favOnly} onClick={() => setFavOnly((v) => !v)}>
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
          <>
            <div className="grid">
              {filtered.slice(0, limit).map((p) => {
                const fav = favs.includes(p.contentid)
                return (
                  <article key={p.contentid} className={p.contentid === selectedKey ? 'card sel' : 'card'}>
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
            {filtered.length > limit && (
              <button type="button" className="ghost more" onClick={() => setLimit((n) => n + PAGE)}>
                더 보기
              </button>
            )}
          </>
        )}
      </section>

      <aside className="detail" aria-label="상세 보기">
        {selected && (
          <div className="box">
            <Plate place={selected} large broken={broken[selectedKey]} onBroken={markBroken} />
            <div className="dbody">
              <div>
                <p className="meta">
                  {selected.region} · {selected.cat}
                </p>
                <h2>{selected.title}</h2>
              </div>
              <p>{selected.overview || (overviews[selectedKey] ?? '설명을 불러오는 중이에요') || '설명 정보 없음'}</p>
              <dl>
                <dt>주소</dt>
                <dd>{selected.addr1}</dd>
                <dt>전화</dt>
                <dd className={selected.tel ? undefined : 'dim'}>{selected.tel || '전화번호 정보 없음'}</dd>
              </dl>
              <button
                type="button"
                className="favbtn"
                aria-pressed={favs.includes(selectedKey)}
                onClick={() => toggleFav(selectedKey)}
              >
                {favs.includes(selectedKey) ? '찜 해제' : '찜하기'}
              </button>
              {source === 'supabase' && (
                <PlacePosts key={selectedKey} contentid={selectedKey} onOpen={onOpenPost} onWrite={onWrite} />
              )}
              <p className="note">
                {source === 'mock'
                  ? '가상 데이터입니다. 백엔드에 인증키를 넣으면 실제 정보로 바뀝니다.'
                  : '출처: 한국관광공사 관광정보 서비스'}
              </p>
            </div>
          </div>
        )}
      </aside>
    </main>
  )
}
