// Keep browser tests on loopback, including when the default ports are occupied.
export const webOrigin = `http://127.0.0.1:${Number(process.env.FRONTEND_PORT || 3300)}`;
export const apiOrigin = `http://127.0.0.1:${Number(process.env.BACKEND_PORT || 8300)}`;
export const demoOrigin = "http://127.0.0.1:3500";
