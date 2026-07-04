export function formatCurrency(value: number): string {
  return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(value);
}

/** Formata em uma moeda arbitraria (contas de operadora multi-moeda), diferente do BRL fixo de formatCurrency. */
export function formatCurrencyIn(value: number, currency: string): string {
  try {
    return new Intl.NumberFormat("pt-BR", { style: "currency", currency }).format(value);
  } catch {
    return `${currency} ${formatNumber(value, 2)}`;
  }
}

export function formatNumber(value: number, digits = 1): string {
  return new Intl.NumberFormat("pt-BR", { maximumFractionDigits: digits }).format(value);
}

/** Abrevia com unidade (k/M/B) em vez de truncar visualmente -- usado em KPIs de cards que
 * precisam caber num espaco fixo mesmo com volumes bem grandes (ex: milhoes de chamadas). */
export function formatCompactNumber(value: number): string {
  const abs = Math.abs(value);
  if (abs >= 1_000_000_000) return `${formatNumber(value / 1_000_000_000, 1)}B`;
  if (abs >= 1_000_000) return `${formatNumber(value / 1_000_000, 1)}M`;
  return formatNumber(value, 1);
}

export function formatCompactCurrency(value: number): string {
  const abs = Math.abs(value);
  if (abs >= 1_000_000_000) return `R$ ${formatNumber(value / 1_000_000_000, 1)}B`;
  if (abs >= 1_000_000) return `R$ ${formatNumber(value / 1_000_000, 1)}M`;
  return formatCurrency(value);
}

/** Mesma ideia para percentuais que explodem quando a base de comparacao (ex: "ontem") era
 * perto de zero -- em vez de "+251150.0%", mostra "+251,2k%". */
export function formatCompactPercent(value: number): string {
  const abs = Math.abs(value);
  const sign = value > 0 ? "+" : "";
  if (abs >= 1_000_000) return `${sign}${formatNumber(value / 1_000_000, 1)}M%`;
  if (abs >= 1_000) return `${sign}${formatNumber(value / 1_000, 1)}k%`;
  return `${sign}${value.toFixed(1)}%`;
}

export function formatDateTime(iso: string): string {
  return new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" }).format(
    new Date(iso)
  );
}

export function formatDate(iso: string): string {
  return new Intl.DateTimeFormat("pt-BR", { dateStyle: "short" }).format(new Date(iso));
}

/** Variacao percentual real entre dois periodos; undefined quando nao ha base de comparacao. */
export function percentChange(current: number, previous: number): number | undefined {
  if (!previous) return undefined;
  return ((current - previous) / Math.abs(previous)) * 100;
}
