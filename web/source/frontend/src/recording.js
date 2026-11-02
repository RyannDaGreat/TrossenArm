import { v4 as uuid } from 'uuid';
const CHUNK_MS = 1000;
const SENSOR_BATCH_MS = 1000;
const MIME_TYPES = ['video/mp4', 'video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm', 'audio/mp4', 'audio/webm'];

/** Command. Read persistent identity, creating it once if absent. @returns {string} Browser identifier. @example identity() // 'c0d…' */
export function identity() {
  let id = localStorage.getItem('trossen-recording-client');
  if (!id) { id = uuid(); localStorage.setItem('trossen-recording-client', id); }
  let tab = sessionStorage.getItem('trossen-recording-tab');
  if (!tab) { tab = uuid(); sessionStorage.setItem('trossen-recording-tab', tab); }
  return `${id}-${tab}`;
}

/** Command. Fetch JSON and report HTTP errors. @param {string} path API path. @param {object} options Fetch options. @returns {Promise<object>} Response. @example request('/api/recording/status') // Promise of status */
export async function request(path, options = {}) {
  const response = await fetch(path, { cache: 'no-store', ...options });
  if (!response.ok) throw new Error(`${path}: ${response.status} ${await response.text()}`);
  return response.json();
}

/** Query. Read browser clock origins together. @returns {object} Millisecond timestamps. @example clocks() // {client_unix_ms: 1793570000000, client_monotonic_ms: 120, time_origin_ms: 1793569999880} */
function clocks() {
  return { client_unix_ms: Date.now(), client_monotonic_ms: performance.now(), time_origin_ms: performance.timeOrigin };
}

/** Command. Manage this browser's raw uploads without controlling robot motors. @param {string} clientId Stable identity. @param {Function} report Visible error callback. @returns {object} Capture controls. @example createCapture('browser-1', console.error) // capture controller */
export function createCapture(clientId, report) {
  let sessionId = null, stream = null, recorder = null, mediaMime = null, sequence = 0, queue = Promise.resolve();
  let events = [], timer = null, xr = null, finishing = null, xrFrames = 0;
  const listeners = [];
  let audioContext = null, analyser = null, samples = null;
  const METER_FFT_SIZE = 256;
  /** Query. Return current participant route. @returns {string} Relative path. @example base() // '/api/recording/session/clients/browser-1' */
  function base() { return `/api/recording/${sessionId}/clients/${clientId}`; }
  /** Command. Queue an observed raw event with browser clock readings. @param {string} type Event name. @param {object} data Raw data. @returns {void} @example event('visibility', {state:'hidden'}) // queued */
  function event(type, data) { if (type === 'xr_frame') xrFrames++; if (sessionId) { events.push({ type, ...clocks(), ...data }); } }
  /** Command. Serialize an upload; failure remains visible and stops later uploads. @param {Function} operation Upload operation. @returns {Promise<void>} Pending chain. @example enqueue(async () => {}) // pending */
  function enqueue(operation) { queue = queue.then(operation); queue.catch(report); return queue; }
  /** Command. Upload current event batch in order. @returns {Promise<void>} Upload chain. @example flush() // pending */
  function flush() {
    if (events.length) {
      const body = JSON.stringify({ events }); events = []; const url = `${base()}/events`;
      enqueue(() => request(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body }));
    }
    return queue;
  }
  /** Command. Measure clock offset and keep raw request/response timings. @returns {Promise<void>} @example sync() // records clock_sync */
  async function sync() {
    const before = clocks(); const server = await request('/api/recording/clock'); const after = clocks();
    event('clock_sync', { before, after, server, round_trip_ms: after.client_monotonic_ms - before.client_monotonic_ms });
  }
  /** Command. Obtain available camera and microphone independently. @returns {Promise<MediaStream>} Active tracks. @example prepare() // requests device permissions */
  async function prepare() {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('Camera and microphone need HTTPS and browser support.');
    if (recorder) { await resumeAudio(); return stream; }
    const nextStream = new MediaStream(stream?.getTracks().filter(track => track.readyState === 'live') || []);
    const requests = ['video', 'audio'].filter(kind => !nextStream.getTracks().some(track => track.kind === kind && track.readyState === 'live'));
    const results = await Promise.allSettled(requests.map(kind => navigator.mediaDevices.getUserMedia({ [kind]: true })));
    for (const [index, result] of results.entries()) {
      if (result.status === 'fulfilled') result.value.getTracks().forEach(track => nextStream.addTrack(track));
      else report(new Error(requests[index] + ': ' + result.reason));
    }
    stream = nextStream;
    if (stream.getAudioTracks().length && !analyser) {
      audioContext ||= new AudioContext(); analyser = audioContext.createAnalyser(); analyser.fftSize = METER_FFT_SIZE;
      samples = new Uint8Array(analyser.fftSize); audioContext.createMediaStreamSource(stream).connect(analyser);
    }
    if (sessionId && !recorder && stream.getTracks().length) startMedia();
    return stream;
  }
  /** Command. Resume microphone metering on a browser gesture. @returns {Promise<void>} @example resumeAudio() // enables live level */
  async function resumeAudio() { audioContext ||= new AudioContext(); await audioContext.resume(); }
  /** Query. Measure current microphone amplitude, from zero to one. @returns {number} Peak level. @example level() // 0.24 */
  function level() {
    if (!analyser) return 0;
    analyser.getByteTimeDomainData(samples);
    return Math.max(...samples.map(value => Math.abs(value - 128))) / 128;
  }
  /** Command. Join a server session, record identity, clocks, and permitted tracks. @param {string} id Session ID. @param {string} name Human device name. @returns {Promise<void>} @example join('session-1', 'Laptop') // records this browser */
  async function join(id, name) {
    if (sessionId === id) return;
    if (sessionId) await finish();
    sessionId = id; mediaMime = null; sequence = 0; queue = Promise.resolve(); events = [];
    event('browser_metadata', { name, device_type: localStorage.getItem('trossen-recording-type') || 'browser', device_type_source: localStorage.getItem('trossen-recording-type') ? 'user_selected' : 'default', client_id: clientId, device_id: localStorage.getItem('trossen-recording-client'), user_agent: navigator.userAgent, platform: navigator.platform, language: navigator.language, languages: navigator.languages, hardware_concurrency: navigator.hardwareConcurrency, device_memory_gb: navigator.deviceMemory, screen: { width: screen.width, height: screen.height, color_depth: screen.colorDepth, pixel_ratio: devicePixelRatio }, viewport: { width: innerWidth, height: innerHeight }, secure_context: isSecureContext, xr_available: !!navigator.xr, media_tracks: stream?.getTracks().map(track => ({ kind: track.kind, label: track.label, settings: track.getSettings(), capabilities: track.getCapabilities?.() })) || [] });
    await sync();
    if (navigator.mediaDevices?.enumerateDevices) event('media_devices', { devices: (await navigator.mediaDevices.enumerateDevices()).map(device => device.toJSON()) });
    if (stream?.getTracks().length) startMedia();
    timer = setInterval(() => { sync().then(flush).catch(report); }, SENSOR_BATCH_MS);
    await flush();
  }
  /** Command. Attach the permitted stream to the current session. @returns {void} @example startMedia() // starts MediaRecorder */
  function startMedia() {
    if (stream?.getTracks().length && !recorder) {
      event('media_tracks', { tracks: stream.getTracks().map(track => ({ kind: track.kind, label: track.label, settings: track.getSettings(), capabilities: track.getCapabilities?.() })) });
      const video = stream.getVideoTracks().length > 0;
      const mimeType = MIME_TYPES.find(type => type.startsWith(video ? 'video/' : 'audio/') && MediaRecorder.isTypeSupported(type));
      if (!mimeType) throw new Error('This browser offers no supported recording format. Robot recording continues.');
      recorder = new MediaRecorder(stream, { mimeType });
      const url = `${base()}/media`;
      recorder.ondataavailable = e => {
        if (!e.data.size) return;
        const part = sequence++;
        mediaMime ||= recorder.mimeType;
        event('media_chunk', { sequence: part, bytes: e.data.size, mime: mediaMime, recorder_timecode_ms: e.timecode });
        enqueue(() => request(`${url}?mime=${encodeURIComponent(mediaMime)}&sequence=${part}&final=false`, { method: 'POST', headers: { 'Content-Type': mediaMime }, body: e.data }));
      };
      recorder.onerror = e => report(e.error || new Error('Browser media recorder failed.'));
      event('media_start', { mime: mimeType }); recorder.start(CHUNK_MS);
    }
  }
  /** Command. Drain final browser chunks before marking this participant complete. @returns {Promise<void>} @example finish() // saved browser data */
  function finish() {
    if (finishing) return finishing;
    if (!sessionId) return Promise.resolve();
    finishing = (async () => {
      clearInterval(timer);
      if (recorder && recorder.state !== 'inactive') await new Promise(resolve => { recorder.addEventListener('stop', resolve, { once: true }); recorder.stop(); });
      event('browser_stop', {}); await flush();
      if (recorder) await request(`${base()}/media?mime=${encodeURIComponent(mediaMime || recorder.mimeType)}&sequence=${sequence}&final=true`, { method: 'POST', body: new Blob() });
      await request(`${base()}/finish`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    })().finally(() => {
      sessionId = null; recorder = null; finishing = null;
    });
    return finishing;
  }
  /** Command. Ask permission and attach motion/orientation listeners. @returns {Promise<void>} @example sensors() // permission and event capture */
  async function sensors() {
    const candidates = [['devicemotion', window.DeviceMotionEvent], ['deviceorientation', window.DeviceOrientationEvent]];
    const permissions = await Promise.all(candidates.map(([, api]) => api?.requestPermission ? api.requestPermission() : Promise.resolve('granted')));
    for (const [index, [name, api]] of candidates.entries()) {
      if (!api) { event('sensor_unavailable', { sensor: name }); continue; }
      if (permissions[index] !== 'granted') throw new Error(`${name} permission denied`);
      if (listeners.some(([registered]) => registered === name)) continue;
      const listener = e => event(name, { event_timestamp_ms: e.timeStamp, alpha: e.alpha, beta: e.beta, gamma: e.gamma, absolute: e.absolute, acceleration: e.acceleration && { x: e.acceleration.x, y: e.acceleration.y, z: e.acceleration.z }, acceleration_including_gravity: e.accelerationIncludingGravity && { x: e.accelerationIncludingGravity.x, y: e.accelerationIncludingGravity.y, z: e.accelerationIncludingGravity.z }, rotation_rate: e.rotationRate && { alpha: e.rotationRate.alpha, beta: e.rotationRate.beta, gamma: e.rotationRate.gamma }, interval_ms: e.interval });
      window.addEventListener(name, listener); listeners.push([name, listener]);
    }
  }
  /** Command. Enter immersive VR and save each frame's viewer and eye transforms. @returns {Promise<void>} @example startVR() // headset permission and pose recording */
  async function startVR() {
    if (xr) return;
    if (!navigator.xr) throw new Error('Immersive WebXR is unavailable in this browser.');
    xr = await navigator.xr.requestSession('immersive-vr', { optionalFeatures: ['local-floor', 'hand-tracking'] });
    const canvas = document.createElement('canvas'); const gl = canvas.getContext('webgl', { xrCompatible: true });
    if (!gl) { await xr.end(); throw new Error('An XR-compatible WebGL context is unavailable.'); }
    await gl.makeXRCompatible(); xr.updateRenderState({ baseLayer: new XRWebGLLayer(xr, gl) });
    const space = await xr.requestReferenceSpace('local');
    space.addEventListener('reset', reset => event('xr_reference_space_reset', { transform: reset.transform && Array.from(reset.transform.matrix) }));
    event('xr_start', { reference_space: 'local', physical_camera_pixels_available: false });
    xr.addEventListener('end', () => { event('xr_end', {}); xr = null; }, { once: true });
    /** Command. Store the unmodified XR frame coordinate matrices and input state. @param {number} time XR timestamp ms. @param {XRFrame} frame Current frame. @returns {void} @example frameLoop(42, frame) // queues xr_frame */
    function frameLoop(time, frame) {
      if (!xr) return;
      const pose = frame.getViewerPose(space);
      if (pose) event('xr_frame', { xr_timestamp_ms: time, emulated_position: pose.emulatedPosition, transform: Array.from(pose.transform.matrix), views: pose.views.map(view => ({ eye: view.eye, transform: Array.from(view.transform.matrix), projection: Array.from(view.projectionMatrix) })), inputs: Array.from(xr.inputSources).map(input => { const grip = input.gripSpace && frame.getPose(input.gripSpace, space); const ray = frame.getPose(input.targetRaySpace, space); return { handedness: input.handedness, profiles: input.profiles, hand_joints: input.hand && Array.from(input.hand.entries()).map(([name, joint]) => { const pose = frame.getJointPose(joint, space); return { name, radius_m: pose?.radius, transform: pose && Array.from(pose.transform.matrix) }; }), target_ray_mode: input.targetRayMode, grip: grip && Array.from(grip.transform.matrix), target_ray: ray && Array.from(ray.transform.matrix), gamepad: input.gamepad && { axes: Array.from(input.gamepad.axes), buttons: input.gamepad.buttons.map(button => ({ value: button.value, pressed: button.pressed, touched: button.touched })) } }; }) });
      gl.bindFramebuffer(gl.FRAMEBUFFER, xr.renderState.baseLayer.framebuffer); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); xr.requestAnimationFrame(frameLoop);
    }
    xr.requestAnimationFrame(frameLoop);
  }
  /** Command. Remove listeners and release local devices on component teardown. @returns {void} @example dispose() // capture released */
  function dispose() { clearInterval(timer); listeners.forEach(([name, listener]) => window.removeEventListener(name, listener)); finish().catch(report).finally(() => { stream?.getTracks().forEach(track => track.stop()); stream = null; if (xr) xr.end().catch(report); if (audioContext) audioContext.close().catch(report); }); }
  return { prepare, resumeAudio, level, join, finish, sensors, startVR, dispose, event, get stream() { return stream; }, get xrFrames() { return xrFrames; }, get sessionId() { return sessionId; }, get vrActive() { return xr !== null; } };
}
