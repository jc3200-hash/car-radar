export const usd = (n) => (n == null ? '—' : `$${Math.round(n).toLocaleString('en-US')}`)

export const miles = (n) => (n == null ? '—' : `${Math.round(n).toLocaleString('en-US')} mi`)

export const kmiles = (n) => (n == null ? '—' : `${Math.round(n / 1000)}k mi`)

export const SOURCE_LABEL = {
  bring_a_trailer: 'Bring a Trailer',
  cars_and_bids: 'Cars & Bids',
  manual: '手动输入',
}
