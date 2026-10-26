// API permission is endpoint-specific; credentials alone never bypass robots.
export function documentedApi(url, { method = 'GET' } = {}) {
  const { origin, pathname } = new URL(url);
  method = method.toUpperCase();
  // Naver Open API terms: https://developers.naver.com/terms/service
  // Search endpoints: https://developers.naver.com/docs/serviceapi/search/news/news.md
  if (origin === 'https://openapi.naver.com' && method === 'GET' &&
      /^\/v1\/search\/news\.(json|xml)$/.test(pathname)) return true;
  // Naver DataLab terms: https://developers.naver.com/terms/service
  // Documented POST endpoint: https://developers.naver.com/docs/serviceapi/datalab/search/search.md
  if (origin === 'https://openapi.naver.com' && method === 'POST' &&
      pathname === '/v1/datalab/search') return true;
  // YouTube API terms: https://developers.google.com/youtube/terms/api-services-terms-of-service
  // search.list: https://developers.google.com/youtube/v3/docs/search/list
  return origin === 'https://www.googleapis.com' && method === 'GET' &&
    pathname === '/youtube/v3/search';
}

export function createAccessPolicy({ robots }) {
  return async (url, request = {}) => {
    if (!documentedApi(url, request)) await robots(url);
  };
}
