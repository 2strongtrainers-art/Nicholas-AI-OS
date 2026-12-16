import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import vm from 'node:vm'

const source = fs.readFileSync(new URL('./check_dist.py', import.meta.url), 'utf8')
const template = source.split('worker = """')[1].split('""" %')[0]
const required = ['./', './index.html', './bundle.js', './manifest.json', './cover.webp']
const optional = ['./optional-language.js', 'https://media.example.test/poster.webp']

function fixture(failedAsset, navigation) {
  const values = ['fixture', JSON.stringify(required), JSON.stringify(optional), JSON.stringify([optional[1]]), '[]']
  let value = 0
  const worker = template.replace(/%s/g, () => values[value++])
  assert.equal(value, values.length)
  const listeners = {}, requests = [], pauses = [], stored = new Map()
  let skipped = 0, maximumConcurrent = 0, installPromise, fetchPromise, networkFetches = 0
  const cache = {
    async addAll(files) {
      requests.push(...files)
      maximumConcurrent = Math.max(maximumConcurrent, files.length)
      await Promise.resolve()
      if (files.includes(failedAsset)) throw Error('Required asset unavailable')
      files.forEach(file => stored.set(file, new Response('cached')))
    },
    async match(request) { return stored.get(typeof request === 'string' ? request : request.url) },
    async put(request, response) { stored.set(typeof request === 'string' ? request : request.url, response) },
    async keys() { return [...stored.keys()] },
    async delete(key) { return stored.delete(key) }
  }
  const context = {
    URL, Response,
    setTimeout(callback, milliseconds) { pauses.push(milliseconds); return setTimeout(callback, 0) },
    caches: { async open() { return cache } },
    fetch: async request => {
      networkFetches++
      if (request.mode === 'navigate') return navigation()
      if (request.url === optional[1]) return {ok:false,type:'opaque',clone() {return this}}
      return new Response('downloaded optional asset', {status: 200})
    },
    self: {
      location: {origin: 'https://app.example.test'},
      addEventListener(type, callback) { listeners[type] = callback },
      async skipWaiting() { skipped++ }
    }
  }
  vm.runInNewContext(worker, context)
  return {
    async install() { listeners.install({waitUntil(promise) { installPromise = promise }}); await installPromise },
    async navigate() {
      const request = {method:'GET',url:'https://app.example.test/',mode:'navigate'}
      listeners.fetch({request,respondWith(promise) {fetchPromise = promise}})
      return fetchPromise
    },
    async fetchOptional() {
      const request = {method:'GET',url:'https://app.example.test/optional-language.js',mode:'cors'}
      listeners.fetch({request,respondWith(promise) {fetchPromise = promise}})
      return {response: await fetchPromise, cached: stored.has(request.url)}
    },
    async fetchImage(url) {
      fetchPromise = undefined
      const request = {method:'GET',url,mode:'no-cors'}
      listeners.fetch({request,respondWith(promise) {fetchPromise = promise}})
      return {response: await fetchPromise, cached: stored.has(url), networkFetches}
    },
    get requests() { return requests }, get skipped() { return skipped },
    get maximumConcurrent() { return maximumConcurrent }, get pauses() { return pauses }
  }
}

test('offline installation retains every required asset while bounding its request burst', async () => {
  const app = fixture()
  await app.install()
  assert.deepEqual(app.requests, required)
  assert.ok(app.maximumConcurrent <= 2)
  assert.ok(app.pauses.length > 0 && app.pauses.every(delay => delay >= 200))
  assert.equal(app.skipped, 1)
})

test('missing required bytes still reject installation and never mark the worker ready', async () => {
  const app = fixture('./bundle.js')
  await assert.rejects(app.install(), /Required asset unavailable/)
  assert.equal(app.skipped, 0)
})

test('optional resources remain downloadable and cached when actually requested', async () => {
  const app = fixture()
  await app.install()
  assert.ok(optional.every(file => !app.requests.includes(file)))
  const result = await app.fetchOptional()
  assert.equal(await result.response.text(), 'downloaded optional asset')
  assert.equal(result.cached, true)
})

test('an explicitly approved poster opaque response is cached on demand and reused', async () => {
  const app = fixture()
  await app.install()
  const first = await app.fetchImage(optional[1])
  assert.equal(first.response.type, 'opaque')
  assert.equal(first.cached, true)
  const second = await app.fetchImage(optional[1])
  assert.equal(second.response, first.response)
  assert.equal(second.networkFetches, first.networkFetches)
})

test('unlisted cross-origin images stay outside the service-worker cache', async () => {
  const app = fixture()
  await app.install()
  const result = await app.fetchImage('https://unlisted.example.test/image.webp')
  assert.equal(result.response, undefined)
  assert.equal(result.cached, false)
  assert.equal(result.networkFetches, 0)
})

test('offline reload restores the installed shell for both network error paths', async () => {
  for (const request of [() => { throw new TypeError('offline') }, () => Response.error()]) {
    const app = fixture(undefined, request)
    await app.install()
    assert.equal(await (await app.navigate()).text(), 'cached')
  }
})

test('online navigation retains the server response and does not hide a 404', async () => {
  const app = fixture(undefined, () => new Response('missing', {status:404}))
  await app.install()
  assert.equal((await app.navigate()).status, 404)
})
