export function canvasAuthorizationUrl(response) {
  let url;
  try {
    url = new URL(response?.authorization_url);
  } catch {
    throw new Error('The Canvas authorization link is invalid.');
  }
  if (url.protocol !== 'https:' || url.username || url.password) {
    throw new Error('The Canvas authorization link is invalid.');
  }
  return url.href;
}
