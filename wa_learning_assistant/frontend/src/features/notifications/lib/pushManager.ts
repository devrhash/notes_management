/** Browser side of Web Push: the service worker, permission, and the subscription the server sends to. */
import { uint8ArrayToUrlBase64, urlBase64ToUint8Array } from '@/lib/base64'
import { pushApi } from '../api'

export const SERVICE_WORKER_URL = '/sw.js'

export function isPushSupported(): boolean {
  return typeof window !== 'undefined' && 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window
}

export function isIos(): boolean {
  return /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
}

/** True when the app runs from the home screen. iPhone gives push only to an installed app. */
export function isStandalone(): boolean {
  const iosStandalone = (navigator as Navigator & { standalone?: boolean }).standalone === true
  return iosStandalone || window.matchMedia('(display-mode: standalone)').matches
}

export async function registerServiceWorker(): Promise<ServiceWorkerRegistration | undefined> {
  if (!('serviceWorker' in navigator)) return undefined
  return navigator.serviceWorker.register(SERVICE_WORKER_URL, { scope: '/' })
}

export async function getSubscription(): Promise<PushSubscription | null> {
  if (!isPushSupported()) return null
  const registration = await navigator.serviceWorker.ready
  return registration.pushManager.getSubscription()
}

function sameKey(subscription: PushSubscription, serverKey: string): boolean {
  const key = subscription.options.applicationServerKey
  return key !== null && uint8ArrayToUrlBase64(key) === serverKey
}

/** Ask for permission (needs a tap), subscribe this device, and send the subscription to the server. */
export async function subscribe(): Promise<PushSubscription> {
  if (!isPushSupported()) throw new Error('This browser cannot get push notifications.')
  const permission = await Notification.requestPermission()
  if (permission !== 'granted') throw new Error('Notifications are blocked. Allow them in the browser or phone settings.')

  const [serverKey, registration] = await Promise.all([pushApi.publicKey(), navigator.serviceWorker.ready])
  let subscription = await registration.pushManager.getSubscription()
  if (subscription && !sameKey(subscription, serverKey)) {
    // The server has new VAPID keys; the old subscription no longer works.
    await subscription.unsubscribe()
    subscription = null
  }
  subscription ??= await registration.pushManager.subscribe({
    userVisibleOnly: true,
    applicationServerKey: urlBase64ToUint8Array(serverKey),
  })
  await pushApi.save(subscription.toJSON())
  return subscription
}

export async function unsubscribe(): Promise<void> {
  const subscription = await getSubscription()
  if (!subscription) return
  await pushApi.remove(subscription.endpoint).catch(() => undefined) // remove it locally in any case
  await subscription.unsubscribe()
}

/**
 * At sign-out: tell the server to stop sending this user's notifications to this device.
 * The browser subscription stays, so the next user who signs in here gets it after syncSubscription.
 */
export async function forgetDeviceOnServer(): Promise<void> {
  const subscription = await getSubscription().catch(() => null)
  if (subscription) await pushApi.remove(subscription.endpoint).catch(() => undefined)
}

/**
 * At app start: if this device has push turned on, send its subscription again.
 * This repairs the server list after a database reset, a key change, or a renewed subscription.
 */
export async function syncSubscription(): Promise<void> {
  if (!isPushSupported() || Notification.permission !== 'granted') return
  const subscription = await getSubscription()
  if (subscription) await subscribe()
}
