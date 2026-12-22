import { PALETTE } from '../lib/tour.js'

// 사진이 없거나 불러오지 못하면 분류 색을 입힌 풍경 그림을 보여 줍니다.
export default function Plate({ place, large = false, onBroken, broken }) {
  const photo = place.firstimage && !broken
  const [sky, sun, far, near] = PALETTE[place.contenttypeid] ?? PALETTE[12]
  return (
    <div className={large ? 'plate large' : 'plate'}>
      {photo ? (
        <img src={place.firstimage} alt="" loading="lazy" onError={() => onBroken(place.contentid)} />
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
