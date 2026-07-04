const TOKEN_COOKIE = "cr_token";

// Nota de seguranca: o token fica em um cookie legivel por JS (nao httpOnly)
// de proposito. O WebSocket de realtime precisa do token como query param
// (handshake de WS no browser nao permite header Authorization custom), e o
// client-side fetch precisa le-lo para montar o header Bearer nas chamadas
// diretas a API. Para uma autenticacao "basica" de MVP isso e aceitavel; em
// producao, endurecer trocando por um proxy server-side para todas as
// chamadas (Route Handlers) mantendo o cookie httpOnly.
export function getClientToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(?:^|; )${TOKEN_COOKIE}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export { TOKEN_COOKIE };
