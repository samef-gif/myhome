// 한국관광공사 TourAPI 코드표와 화면용 변환 함수입니다.
// 법정동 시·도 코드
export const AREA = { 11: '서울', 26: '부산', 51: '강원', 50: '제주' }

export const TYPE = { 12: '관광지', 14: '문화시설', 15: '축제공연행사', 39: '음식점' }

export const CATEGORIES = ['전체', '관광지', '문화시설', '축제공연행사', '음식점']

// 이미지가 없을 때 쓰는 풍경 그림의 색 (하늘, 해, 먼 언덕, 가까운 언덕)
export const PALETTE = {
  12: ['#BFE3F2', '#F6C945', '#5FA37E', '#2F7D5B'],
  14: ['#D9D3EE', '#F4B6A0', '#8C84C2', '#5B5496'],
  15: ['#F6CFDA', '#FFF3D2', '#DE7A98', '#B2456B'],
  39: ['#FBE3B8', '#FFF3D2', '#E7A55B', '#C4742B'],
}

// 응답에서 항목 목록을 꺼냅니다.
// - 가상 데이터: { items: [...] }
// - 실제 TourAPI: { response: { body: { items: { item: [...] } } } }
//   (결과가 1건이면 배열이 아닌 객체, 0건이면 items가 빈 문자열로 옵니다)
export function toItems(data) {
  const list = data?.response?.body?.items ?? data?.items
  const item = Array.isArray(list) ? list : list?.item
  if (!item) return []
  return Array.isArray(item) ? item : [item]
}

// API 설명에 섞인 HTML 태그를 걷어 냅니다.
export function cleanText(text) {
  return (text ?? '').replace(/<br\s*\/?>/gi, ' ').replace(/<[^>]*>/g, '').trim()
}

export function normalize(item) {
  return {
    ...item,
    region: AREA[item.lDongRegnCd] ?? '기타',
    overview: cleanText(item.overview),
    cat: TYPE[item.contenttypeid] ?? '기타',
  }
}
