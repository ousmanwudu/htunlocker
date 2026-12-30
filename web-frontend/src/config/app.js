export const appConfig = {
  name: import.meta.env.VITE_APP_NAME,
  subtitle: import.meta.env.VITE_APP_SUBTITLE,
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL,
  socketUrl: import.meta.env.VITE_SOCKET_URL,
};

if (!appConfig.name || !appConfig.subtitle || !appConfig.apiBaseUrl) {
  throw new Error('VITE_APP_NAME, VITE_APP_SUBTITLE, and VITE_API_BASE_URL must be set');
}
