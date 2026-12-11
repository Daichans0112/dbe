'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');
const { gunzipSync } = require('node:zlib');

const source = fs.readFileSync(path.join(__dirname, '..', 'persistence.js'), 'utf8');
const snapshot = {auto: JSON.stringify({teams: '東京'.repeat(5000), unusual: '\ud800'}),
                  1: '{"career":"旧版"}', 2: '{"slot":2}', 3: '{"slot":3}'};

function browser(stored, options = {}) {
  const restored = [], downloads = [];
  const memory = {stored, rejectWrites: false, writeCount: 0};
  const database = {
    transaction() {
      const transaction = {
        abort() { transaction.onabort(); },
        objectStore() {
          return {
            get(key) {
              const request = {};
              queueMicrotask(() => {
                if (key==='exhibits-v1' && options.exhibitError) {
                  request.error=Error('unreadable exhibits');
                  request.onerror();
                  return;
                }
                request.result = key==='exhibits-v1' ? undefined : structuredClone(memory.stored);
                request.onsuccess();
              });
              return request;
            },
            put(value) {
              queueMicrotask(() => {
                if (memory.rejectWrites) {
                  transaction.error = Error('injected abort');
                  transaction.onabort();
                  return;
                }
                memory.stored = structuredClone(value);
                memory.writeCount += 1;
                transaction.oncomplete();
              });
            }
          };
        }
      };
      return transaction;
    }
  };
  const context = vm.createContext({
    indexedDB: {open() {
      const request = {};
      queueMicrotask(() => {
        request.result = database;
        request.onsuccess();
      });
      return request;
    }},
    location: {origin: 'http://localhost', pathname: '/dbe/'},
    performance,
    window: {},
    Blob,
    Response,
    URL: {createObjectURL(blob) { downloads.push({blob}); return 'blob:test'; }, revokeObjectURL() {}},
    document: {createElement() { return {click() { downloads.at(-1).name=this.download; }}; }},
    setTimeout() {},
    CompressionStream: options.withoutStreams ? undefined : options.codec ?? CompressionStream,
    DecompressionStream: options.withoutStreams ? undefined : DecompressionStream,
    async request(message, captureSlots) {
      if (message.op === 'restore') restored.push(message.slots);
      if (message.op === 'snapshot') return options.nextSnapshot ?? snapshot;
      if (captureSlots) {
        if(options.externalWrite)memory.stored=options.externalWrite;
        return {view: {}, slots: options.nextSnapshot ?? snapshot};
      }
      return {};
    },
    stopWorker() { throw Error('unexpected stop'); }
  });
  vm.runInContext(source, context);
  return {run: expression => vm.runInContext(expression, context), memory, restored, downloads};
}

test('reads legacy slots intact, compresses all slots on next write, and decodes losslessly', async () => {
  const app = browser(snapshot);
  assert.deepEqual(await app.run('readSlots()'), snapshot);
  assert.equal(app.memory.writeCount, 0);
  await app.run("durableAction({op:'advance'})");
  assert.equal(app.memory.writeCount, 1);
  const packed = app.memory.stored;
  assert.equal(packed.format, 'DBE-slots-gzip-1');
  assert.ok(packed.bytes.byteLength < Buffer.byteLength(JSON.stringify(snapshot)));
  assert.deepEqual(JSON.parse(gunzipSync(Buffer.from(packed.bytes))), snapshot);
  assert.equal(JSON.stringify(await app.run('readSlots()')), JSON.stringify(snapshot));
});

test('keeps empty and small saves readable, including browsers without native streams', async () => {
  const tiny = browser(undefined);
  assert.equal(JSON.stringify(await tiny.run('readSlots()')), '{}');
  await tiny.run("writeSlots({auto:'{}'})");
  assert.equal(JSON.stringify(tiny.memory.stored), '{"auto":"{}"}');

  const legacyApp = browser(snapshot, {withoutStreams: true});
  await legacyApp.run("durableAction({op:'advance'})");
  assert.deepEqual(legacyApp.memory.stored, snapshot);
});

test('a compressor failure falls back, while an existing compressed record is preserved on codec absence', async () => {
  const failedCodec = browser(snapshot, {codec: class {
    constructor() { throw Error('no encoder'); }
  }});
  await failedCodec.run("durableAction({op:'advance'})");
  assert.deepEqual(failedCodec.memory.stored, snapshot);
  const encoder = browser(snapshot);
  await encoder.run("durableAction({op:'advance'})");
  const downgraded = browser(encoder.memory.stored, {withoutStreams: true});
  await assert.rejects(downgraded.run('readSlots()'), /圧縮された保存データ/);
  assert.deepEqual(downgraded.memory.stored, encoder.memory.stored);
});

test('handles transaction abort by restoring the exact previous snapshot', async () => {
  const app = browser({auto: '{"before":42}'});
  app.memory.rejectWrites = true;
  await assert.rejects(app.run("durableAction({op:'advance'})"), /injected abort/);
  assert.equal(app.memory.writeCount, 0);
  assert.deepEqual(app.restored, [{auto: '{"before":42}'}]);
  assert.deepEqual(app.memory.stored, {auto: '{"before":42}'});
});

test('a corrupt compressed record causes an explicit read failure and is never overwritten', async () => {
  const invalid = {format: 'DBE-slots-gzip-1', bytes: new Uint8Array([1, 2, 3]).buffer};
  const app = browser(invalid);
  await assert.rejects(app.run("durableAction({op:'advance'})"), /圧縮された保存データ/);
  assert.equal(app.memory.writeCount, 0);
  assert.deepEqual(app.memory.stored, invalid);
});

test('preserves an existing compressed checkpoint byte-for-byte on a later write abort', async () => {
  const initial = browser(snapshot);
  await initial.run("durableAction({op:'advance'})");
  const previous = structuredClone(initial.memory.stored);
  const altered = {...snapshot, '2':'{"slot":31}'};
  const next = browser(previous, {nextSnapshot: altered});
  next.memory.rejectWrites = true;

  await assert.rejects(next.run("durableAction({op:'advance'})"), /injected abort/);
  assert.equal(next.memory.writeCount, 0);
  assert.equal(JSON.stringify(next.restored), JSON.stringify([snapshot]));
  assert.deepEqual(next.memory.stored, previous);
  assert.equal(JSON.stringify(await next.run("readSlots()")), JSON.stringify(snapshot));
});

test('warm verified saves skip inflation and reread on external change', async () => {
  const app=browser(snapshot);
  await app.run("durableAction({op:'advance'})");
  assert.equal(await app.run('window.lastPerformance.cachedValidation'),false);
  await app.run("durableAction({op:'advance'})");
  assert.equal(await app.run('window.lastPerformance.cachedValidation'),true);
  const replacement={...snapshot,2:'{"changedInOtherTab":true}'};
  const fresh=browser(snapshot,{nextSnapshot:replacement});
  await fresh.run("durableAction({op:'advance'})");
  app.memory.stored=fresh.memory.stored;
  await assert.rejects(app.run("durableAction({op:'advance'})"), /別の画面/);
  assert.equal(app.memory.writeCount,2);
  assert.equal(app.run('window.recoveryRequired'),true);
  assert.deepEqual(app.memory.stored,fresh.memory.stored);
});

test('a changed corrupt byte cannot reuse warm validation', async () => {
  const app=browser(snapshot);
  await app.run("durableAction({op:'advance'})");
  const bytes=new Uint8Array(app.memory.stored.bytes);
  bytes[0]^=1;
  await assert.rejects(app.run("durableAction({op:'advance'})"), /圧縮された保存データ/);
  assert.equal(app.memory.writeCount,1);
});


test('a concurrent write inside the worker gap aborts the atomic overwrite', async () => {
  const newer={auto:'{"newCareer":1}',1:'{"manual":2}'};
  const app=browser({auto:'{"previous":1}'},{externalWrite:newer});
  await app.run('restoreFromStorage()');
  await assert.rejects(app.run("durableAction({op:'advance'})"),/別の画面/);
  assert.equal(app.run('window.recoveryRequired'),true);
  assert.equal(app.memory.writeCount,0);
  assert.deepEqual(app.memory.stored,newer);
  assert.deepEqual(app.restored.at(-1),newer);
});

test('recovery downloads compressed bytes unchanged when decompression is unavailable', async () => {
  const bytes=new Uint8Array([31,139,0,10]).buffer;
  const app=browser({format:'DBE-slots-gzip-1',bytes},{withoutStreams:true});
  await app.run('exportRecovery()');
  assert.equal(app.downloads[0].name,'DBE-recovery-slots.json.gz');
  assert.deepEqual(await app.downloads[0].blob.arrayBuffer(),bytes);
  assert.equal(app.memory.writeCount,0);
});

test('recovery exports all career slots even when the museum cannot be read', async () => {
  const app = browser(snapshot, {exhibitError:true});
  assert.match(await app.run('exportRecovery()'), /展示データは読み取れなかった/);
  assert.equal(app.downloads[0].name, 'DBE-recovery-slots.json');
  const backup=JSON.parse(await app.downloads[0].blob.text());
  assert.deepEqual(backup,{format:'DBE-slots-1',slots:snapshot});
  assert.equal(app.memory.writeCount,0);
});
