import { uint8ArrayToUrlBase64, urlBase64ToUint8Array } from '@/lib/base64'

describe('base64url helpers', () => {
  it('round-trips bytes, with and without padding', () => {
    for (const length of [1, 2, 3, 32, 65]) {
      const bytes = Uint8Array.from({ length }, (_, i) => (i * 37 + 250) % 256)
      const text = uint8ArrayToUrlBase64(bytes)
      expect(text).not.toMatch(/[+/=]/)
      expect(Array.from(urlBase64ToUint8Array(text))).toEqual(Array.from(bytes))
    }
  })

  it('reads a key with url-safe characters', () => {
    expect(Array.from(urlBase64ToUint8Array('-_8'))).toEqual([251, 255])
  })
})
