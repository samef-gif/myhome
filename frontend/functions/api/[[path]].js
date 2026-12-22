// Pages에서 /api 요청을 백엔드 Worker(서비스 바인딩 이름: API)로 그대로 넘깁니다.
// 화면과 API의 주소가 같아서 CORS 설정이 필요 없습니다.
export const onRequest = ({ request, env }) => env.API.fetch(request)
