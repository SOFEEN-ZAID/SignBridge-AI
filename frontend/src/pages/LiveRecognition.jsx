
import { useState, useRef, useEffect } from 'react'

import {
  Camera,
  CameraOff,
  FlipHorizontal,
  Volume2,
  Copy,
  Trash2,
  Delete,
  Hand,
  Activity,
  Brain,
  RefreshCw
} from 'lucide-react'

const API = 'http://127.0.0.1:8000/api/recognition'

const MODES = [
  { value: 'LANDMARK', label: 'Random Forest' },
  { value: 'STATIC', label: 'CNN' },
  { value: 'DYNAMIC', label: 'LSTM' },
  { value: 'AUTO', label: 'AUTO Hybrid' }
]

export default function LiveRecognition({
  language = 'ASL',
  dark = true
}) {

  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const requestRef = useRef(0)
  const canvasRef = useRef(null)

  const pendingRef = useRef(Promise.resolve())

  const trackingRef = useRef({
    candidate: '',
    started: 0,
    lastAccepted: '',
    releaseStarted: null
  })

  const [active, setActive] = useState(false)
  const [starting, setStarting] = useState(false)
  const [mirror, setMirror] = useState(true)

  const [sentence, setSentence] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const [mode, setMode] = useState('LANDMARK')
  const [prediction, setPrediction] = useState(null)

  const [connected, setConnected] = useState(false)
  const [backendError, setBackendError] = useState('')

  const [autoBuild, setAutoBuild] = useState(true)
  const [fps, setFps] = useState(0)

  const [devices, setDevices] = useState([])
  const [deviceId, setDeviceId] = useState('')

  const [resetVersion, setResetVersion] = useState(0)

  const currentMode =
    language === 'ISL' && mode === 'DYNAMIC'
      ? 'LANDMARK'
      : mode

  const panel = dark
    ? 'bg-slate-900 border-slate-800'
    : 'bg-white border-slate-200'

  const muted = dark
    ? 'text-slate-400'
    : 'text-slate-500'

  const buttonStyle =
    'bg-slate-500/10 rounded-xl px-4 py-3 flex items-center gap-2'

  function resetTracking() {
    trackingRef.current = {
      candidate: '',
      started: 0,
      lastAccepted: '',
      releaseStarted: null
    }
  }

  async function apiRequest(path, options = {}) {

    const response = await fetch(`${API}${path}`, {
      ...options,
      signal: AbortSignal.timeout(30000)
    })

    if (!response.ok) {

      const body = await response.json().catch(() => ({}))

      throw new Error(
        typeof body.detail === 'string'
          ? body.detail
          : `API error ${response.status}`
      )
    }

    return response.json()
  }

  // Check backend connection

  useEffect(() => {

    let cancelled = false

    async function checkConnection() {

      try {

        await apiRequest('/status')

        if (!cancelled) {
          setConnected(true)
          setBackendError('')
        }

      } catch {

        if (!cancelled) {
          setConnected(false)
          setBackendError(
            'FastAPI is offline. Start the backend server.'
          )
        }
      }
    }

    checkConnection()

    const interval = setInterval(checkConnection, 5000)

    return () => {
      cancelled = true
      clearInterval(interval)
    }

  }, [])

  // Find available cameras

  async function loadCameras() {

    try {

      const available =
        await navigator.mediaDevices.enumerateDevices()

      setDevices(
        available.filter(
          device => device.kind === 'videoinput'
        )
      )

    } catch {
      // Camera permissions may not be available yet.
    }
  }

  useEffect(() => {

    loadCameras()

    return () => {

      requestRef.current += 1

      streamRef.current?.getTracks().forEach(
        track => track.stop()
      )

      streamRef.current = null
    }

  }, [])

  // Start camera

  async function startCamera() {

    if (active || starting) return

    setError('')
    setStarting(true)

    const request = ++requestRef.current

    try {

      if (!navigator.mediaDevices?.getUserMedia) {

        throw new Error(
          'Camera requires localhost or HTTPS.'
        )
      }

      const constraints = {
        width: { ideal: 640 },
        height: { ideal: 480 }
      }

      if (deviceId) {
        constraints.deviceId = { exact: deviceId }
      }

      const stream =
        await navigator.mediaDevices.getUserMedia({
          video: constraints,
          audio: false
        })

      if (
        request !== requestRef.current ||
        !videoRef.current
      ) {

        stream.getTracks().forEach(
          track => track.stop()
        )

        return
      }

      streamRef.current = stream
      videoRef.current.srcObject = stream

      resetTracking()

      setPrediction(null)
      setActive(true)

      loadCameras()

    } catch (err) {

      if (request === requestRef.current) {
        setError(err.message)
      }

    } finally {

      if (request === requestRef.current) {
        setStarting(false)
      }
    }
  }

  // Stop camera

  function stopCamera() {

    requestRef.current += 1

    streamRef.current?.getTracks().forEach(
      track => track.stop()
    )

    streamRef.current = null

    if (videoRef.current) {
      videoRef.current.srcObject = null
    }

    setActive(false)
    setStarting(false)
    setPrediction(null)
    setFps(0)

    resetTracking()
  }

  // Automatically build sentences

  function processPrediction(result) {

    const tracking = trackingRef.current
    const now = performance.now()

    if (result.hands_detected === 0) {

      tracking.candidate = ''
      tracking.started = 0

      if (tracking.releaseStarted === null) {
        tracking.releaseStarted = now
      }

      if (now - tracking.releaseStarted >= 400) {
        tracking.lastAccepted = ''
      }

      return
    }

    tracking.releaseStarted = null

    if (
      !result.accepted ||
      !/^[A-Z]$/.test(result.sign)
    ) {

      tracking.candidate = ''
      tracking.started = 0

      return
    }

    const sign = result.sign

    if (sign === tracking.lastAccepted) return

    // Dynamic signs are already stabilized
    // by the backend movement model.

    if (result.type === 'dynamic') {

      setSentence(previous =>
        (previous + sign).slice(0, 500)
      )

      tracking.lastAccepted = sign
      tracking.candidate = ''

      return
    }

    // Static signs must be held for one second.

    if (tracking.candidate !== sign) {

      tracking.candidate = sign
      tracking.started = now

      return
    }

    if (now - tracking.started >= 1000) {

      setSentence(previous =>
        (previous + sign).slice(0, 500)
      )

      tracking.lastAccepted = sign
      tracking.candidate = ''
    }
  }

  // Continuous AI recognition

  useEffect(() => {

    if (!active) return

    let cancelled = false
    let timer = null

    resetTracking()
    setPrediction(null)

    function schedule(delay = 80) {

      if (!cancelled) {
        timer = setTimeout(predictFrame, delay)
      }
    }

    async function predictFrame() {

      if (cancelled) return

      const video = videoRef.current
      const canvas = canvasRef.current

      if (
        !video ||
        !canvas ||
        video.readyState < 2 ||
        !video.videoWidth
      ) {

        schedule(100)
        return
      }

      const started = performance.now()

      try {

        const scale = Math.min(
          1,
          640 / video.videoWidth
        )

        canvas.width = Math.round(
          video.videoWidth * scale
        )

        canvas.height = Math.round(
          video.videoHeight * scale
        )

        const context = canvas.getContext('2d')

        context.drawImage(
          video,
          0,
          0,
          canvas.width,
          canvas.height
        )

        const blob = await new Promise(resolve => {

          canvas.toBlob(
            resolve,
            'image/jpeg',
            0.8
          )
        })

        if (cancelled) return

        if (!blob) {
          schedule(100)
          return
        }

        const form = new FormData()

        form.append('image', blob, 'frame.jpg')
        form.append('language', language)
        form.append('mode', currentMode)

        // Only one prediction request at a time.

        const request = pendingRef.current
          .catch(() => {})
          .then(() => {

            if (cancelled) return null

            return apiRequest('/predict', {
              method: 'POST',
              body: form
            })
          })

        pendingRef.current = request

        const result = await request

        if (cancelled || !result) return

        setPrediction(result)
        setConnected(true)
        setBackendError('')

        if (autoBuild) {
          processPrediction(result)
        }

        const elapsed =
          performance.now() - started

        const delay = Math.max(
          0,
          80 - elapsed
        )

        setFps(
          1000 / Math.max(80, elapsed)
        )

        schedule(delay)

      } catch (err) {

        if (cancelled) return

        setPrediction(null)
        setConnected(false)
        setBackendError(err.message)
        setFps(0)

        resetTracking()

        schedule(1000)
      }
    }

    async function initialize() {

      try {

        const request = pendingRef.current
          .catch(() => {})
          .then(async () => {

            if (cancelled) return

            await apiRequest('/initialize', {
              method: 'POST'
            })

            if (cancelled) return

            await apiRequest('/reset', {
              method: 'POST'
            })
          })

        pendingRef.current = request

        await request

        if (cancelled) return

        setConnected(true)
        setBackendError('')

        schedule(0)

      } catch (err) {

        if (!cancelled) {

          setConnected(false)
          setBackendError(err.message)

          timer = setTimeout(initialize, 2000)
        }
      }
    }

    initialize()

    return () => {

      cancelled = true

      if (timer !== null) {
        clearTimeout(timer)
      }
    }

  }, [
    active,
    language,
    currentMode,
    autoBuild,
    resetVersion
  ])

  // Speech synthesis

  function speakSentence() {

    if (!sentence.trim()) return

    if (!('speechSynthesis' in window)) {

      setMessage('Speech is not supported.')
      return
    }

    window.speechSynthesis.cancel()

    const speech =
      new SpeechSynthesisUtterance(sentence)

    speech.lang = 'en-IN'
    speech.rate = 0.9

    speech.onend = () =>
      setMessage('Speech completed.')

    speech.onerror = () =>
      setMessage('Speech could not be completed.')

    window.speechSynthesis.speak(speech)

    setMessage('Speech requested.')
  }

  
  async function saveSentence() {

    if (!sentence.trim() || saving) return

    setSaving(true)
    setMessage('Saving sentence...')

    try {

      const response = await fetch(
        'http://127.0.0.1:8000/api/history/sentences',
        {
          method: 'POST',

          headers: {
            'Content-Type': 'application/json'
          },

          body: JSON.stringify({
            language: language,
            sentence: sentence.trim()
          }),

          signal: AbortSignal.timeout(10000)
        }
      )

      const result = await response.json()

      if (!response.ok || !result.success) {

        throw new Error(
          typeof result.detail === 'string'
            ? result.detail
            : 'Unable to save sentence'
        )
      }

      setMessage(
        'Sentence saved successfully to history.'
      )

    } catch (err) {

      setMessage(
        'Save failed: ' + err.message
      )

    } finally {

      setSaving(false)
    }
  }



  // Copy sentence

  async function copySentence() {

    if (!sentence.trim()) return

    try {

      await navigator.clipboard.writeText(sentence)

      setMessage('Sentence copied successfully.')

    } catch {

      setMessage('Unable to copy sentence.')
    }
  }

  const confidence = Math.max(
    0,
    Math.min(100, Number(prediction?.confidence) || 0)
  )

  const accepted = prediction?.accepted === true

  return (

    <div className="space-y-6">

      <div className="flex flex-wrap items-center
        justify-between gap-4">

        <div>

          <h1 className="text-3xl font-bold">
            Live Sign Recognition
          </h1>

          <p className={`mt-2 ${muted}`}>
            Real-time AI-powered sign language workspace
          </p>

        </div>

        <div className={`px-4 py-2 rounded-full
          text-sm font-medium ${
            connected
              ? 'bg-emerald-500/10 text-emerald-500'
              : 'bg-red-500/10 text-red-500'
          }`}>

          {connected
            ? '● Backend Online'
            : '● Backend Offline'}

        </div>

      </div>

      <div className="grid grid-cols-1
        xl:grid-cols-3 gap-6">

        {/* CAMERA WORKSPACE */}

        <section className={`xl:col-span-2
          border rounded-2xl p-5 ${panel}`}>

          <div className="flex items-center
            justify-between mb-4">

            <h2 className="font-semibold
              flex items-center gap-2">

              <Camera className="text-cyan-500"/>
              Live Camera

            </h2>

            <span className={`text-sm ${
              active ? 'text-emerald-500' : muted
            }`}>

              {active ? '● Active' : '● Offline'}

            </span>

          </div>

          <div className="relative aspect-video
            bg-black rounded-xl overflow-hidden">

            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className={`w-full h-full object-contain
                ${mirror ? '-scale-x-100' : ''}`}
            />

            <canvas
              ref={canvasRef}
              className="hidden"
            />

            {!active && (

              <div className="absolute inset-0
                flex flex-col items-center
                justify-center text-slate-400">

                <CameraOff size={60}/>

                <p className="mt-4">

                  {starting
                    ? 'Connecting camera...'
                    : 'Camera is turned off'}

                </p>

              </div>

            )}

            <div className="absolute top-3 left-3
              bg-black/70 px-3 py-2 rounded-lg
              text-white text-sm">

              {language} | {currentMode}

            </div>

            {active && (

              <div className="absolute top-3 right-3
                bg-black/70 px-3 py-2 rounded-lg
                text-emerald-400 text-sm">

                {fps.toFixed(1)} AI FPS

              </div>

            )}

            {active && accepted && (

              <div className="absolute bottom-4 left-4
                bg-emerald-600/90 text-white
                rounded-xl px-5 py-3">

                <span className="text-3xl font-bold">
                  {prediction.sign}
                </span>

                <span className="ml-3 text-sm">
                  {confidence.toFixed(1)}%
                </span>

              </div>

            )}

          </div>

          {error && (

            <p className="text-red-500 mt-3 text-sm">
              {error}
            </p>

          )}

          {backendError && (

            <p className="text-amber-500 mt-3 text-sm">
              {backendError}
            </p>

          )}

          <div className="grid grid-cols-1
            md:grid-cols-2 gap-4 mt-5">

            <div>

              <label className={`text-sm ${muted}`}>
                Select Camera
              </label>

              <select
                value={deviceId}
                disabled={active || starting}
                onChange={e => setDeviceId(e.target.value)}
                className={`w-full mt-2 p-3 border
                  rounded-xl ${panel}`}
              >

                <option value="">
                  Default Camera
                </option>

                {devices.map((device, index) => (

                  <option
                    key={device.deviceId || index}
                    value={device.deviceId}
                  >

                    {device.label || `Camera ${index + 1}`}

                  </option>

                ))}

              </select>

            </div>

            <div>

              <label className={`text-sm ${muted}`}>
                Recognition Model
              </label>

              <select
                value={currentMode}
                onChange={e => setMode(e.target.value)}
                className={`w-full mt-2 p-3 border
                  rounded-xl ${panel}`}
              >

                {MODES.map(item => (

                  <option
                    key={item.value}
                    value={item.value}
                    disabled={
                      language === 'ISL' &&
                      item.value === 'DYNAMIC'
                    }
                  >

                    {item.label}

                  </option>

                ))}

              </select>

            </div>

          </div>

          <div className="flex flex-wrap gap-3 mt-5">

            <button
              onClick={startCamera}
              disabled={active || starting}
              className="bg-cyan-500 text-slate-950
                px-4 py-3 rounded-xl font-semibold
                flex items-center gap-2
                disabled:opacity-40"
            >

              <Camera size={18}/>
              Start Camera

            </button>

            <button
              onClick={stopCamera}
              disabled={!active && !starting}
              className="bg-red-500/10 text-red-500
                px-4 py-3 rounded-xl
                flex items-center gap-2
                disabled:opacity-40"
            >

              <CameraOff size={18}/>
              Stop

            </button>

            <button
              onClick={() => setMirror(value => !value)}
              className={buttonStyle}
            >

              <FlipHorizontal size={18}/>
              Mirror: {mirror ? 'On' : 'Off'}

            </button>

            <button
              onClick={() => {
                resetTracking()
                setResetVersion(value => value + 1)
              }}
              className={buttonStyle}
            >

              <RefreshCw size={18}/>
              Reset AI

            </button>

          </div>

        </section>

        {/* AI RECOGNITION PANEL */}

        <section className={`border rounded-2xl
          p-5 space-y-5 ${panel}`}>

          <h2 className="font-semibold
            flex items-center gap-2">

            <Brain className="text-purple-500"/>
            AI Recognition

          </h2>

          <div className="bg-cyan-500/5
            rounded-xl p-6 text-center">

            <Hand
              size={48}
              className="mx-auto text-cyan-500"
            />

            <p className={`mt-4 text-sm ${muted}`}>
              Recognized Sign
            </p>

            <h2 className={`text-5xl font-bold mt-2 ${
              accepted
                ? 'text-emerald-500'
                : 'text-slate-400'
            }`}>

              {accepted ? prediction.sign : '--'}

            </h2>

            {!accepted &&
              prediction?.top_predictions?.length > 0 && (

                <p className="text-sm mt-3 text-amber-500">

                  Candidate: {
                    prediction.top_predictions[0].sign
                  }

                </p>

            )}

          </div>

          <div>

            <div className="flex justify-between
              text-sm mb-2">

              <span>Model Confidence</span>

              <span>
                {confidence.toFixed(1)}%
              </span>

            </div>

            <div className="h-3 rounded-full
              bg-slate-500/20 overflow-hidden">

              <div
                className={`h-full rounded-full
                  transition-all duration-150 ${
                    accepted
                      ? 'bg-emerald-500'
                      : 'bg-amber-500'
                  }`}
                style={{
                  width: `${confidence}%`
                }}
              />

            </div>

          </div>

          <div className="space-y-3 text-sm">

            {[
              ['Language', language],
              ['Mode', currentMode],
              ['Model', prediction?.source_model || '--'],
              ['Hands', prediction?.hands_detected ?? 0],
              [
                'Model Ready',
                prediction?.model_ready ? 'Yes' : '--'
              ]
            ].map(([label, value]) => (

              <div
                key={label}
                className="flex justify-between gap-3"
              >

                <span className={muted}>
                  {label}
                </span>

                <span>{value}</span>

              </div>

            ))}

          </div>

          {/* Top predictions */}

          <div className="space-y-3">

            <h3 className="font-semibold text-sm">
              Top Predictions
            </h3>

            {prediction?.top_predictions?.length > 0
              ? prediction.top_predictions.map(item => (

                <div key={item.sign}>

                  <div className="flex justify-between
                    text-sm mb-1">

                    <span>{item.sign}</span>

                    <span>
                      {Number(item.confidence).toFixed(1)}%
                    </span>

                  </div>

                  <div className="h-2 bg-slate-500/20
                    rounded-full overflow-hidden">

                    <div
                      className="h-full bg-cyan-500
                        rounded-full"
                      style={{
                        width: `${Math.max(
                          0,
                          Math.min(
                            100,
                            Number(item.confidence) || 0
                          )
                        )}%`
                      }}
                    />

                  </div>

                </div>

              ))
              : (

                <p className={`text-sm ${muted}`}>
                  Waiting for hand signs...
                </p>

              )}

          </div>

          {/* Dynamic movement progress */}

          {(currentMode === 'DYNAMIC' ||
            currentMode === 'AUTO') && (

            <div>

              <div className="flex justify-between
                text-sm mb-2">

                <span>Movement Progress</span>

                <span>
                  {prediction?.sequence_progress || 0}%
                </span>

              </div>

              <div className="h-2 bg-slate-500/20
                rounded-full overflow-hidden">

                <div
                  className="h-full bg-purple-500"
                  style={{
                    width: `${Math.max(
                      0,
                      Math.min(
                        100,
                        prediction?.sequence_progress || 0
                      )
                    )}%`
                  }}
                />

              </div>

            </div>

          )}

          <div className={`rounded-xl p-3
            flex items-center gap-2 text-sm ${
              accepted
                ? 'bg-emerald-500/10 text-emerald-500'
                : 'bg-amber-500/10 text-amber-500'
            }`}>

            <Activity size={18}/>

            {prediction?.status ||
              (active
                ? 'Waiting for AI prediction...'
                : 'Start camera to recognize signs')}

          </div>

        </section>

      </div>

      {/* SENTENCE WORKSPACE */}

      <section className={`border rounded-2xl
        p-6 ${panel}`}>

        <div className="flex flex-wrap
          justify-between items-center gap-3">

          <h2 className="text-lg font-semibold">
            Sentence Workspace
          </h2>

          <button
            onClick={() => setAutoBuild(value => !value)}
            className={`px-4 py-2 rounded-xl text-sm ${
              autoBuild
                ? 'bg-emerald-500/10 text-emerald-500'
                : 'bg-slate-500/10'
            }`}
          >

            Auto Build: {autoBuild ? 'ON' : 'OFF'}

          </button>

        </div>

        <textarea
          value={sentence}
          onChange={e => {
            setSentence(e.target.value)
            setMessage('')
          }}
          maxLength={500}
          placeholder="Recognized letters will appear here..."
          className="w-full mt-4 min-h-32
            bg-slate-500/5 border
            border-slate-500/20 rounded-xl
            p-4 outline-none focus:border-cyan-500
            text-xl"
        />

        <p className={`text-xs mt-2 ${muted}`}>
          {sentence.length}/500 characters
        </p>

        <div className="flex flex-wrap gap-3 mt-4">

          <button
            onClick={speakSentence}
            className="bg-cyan-500 text-slate-950
              font-semibold rounded-xl px-4 py-3
              flex items-center gap-2"
          >

            <Volume2 size={18}/>
            Speak

          </button>

          <button
  onClick={saveSentence}
  disabled={saving || !sentence.trim()}
  className="bg-emerald-500 text-white
    rounded-xl px-4 py-3 font-semibold
    disabled:opacity-40"
>
  {saving ? 'Saving...' : 'Save Sentence'}
</button>

          <button
            onClick={copySentence}
            className={buttonStyle}
          >

            <Copy size={18}/>
            Copy

          </button>

          <button
            onClick={() =>
              setSentence(value =>
                (value + ' ').slice(0, 500)
              )
            }
            className={buttonStyle}
          >

            Space

          </button>

          <button
            onClick={() =>
              setSentence(value => value.slice(0, -1))
            }
            className={buttonStyle}
          >

            <Delete size={18}/>
            Backspace

          </button>

          <button
            onClick={() => {
              setSentence('')
              setMessage('')
            }}
            className="bg-red-500/10 text-red-500
              rounded-xl px-4 py-3
              flex items-center gap-2"
          >

            <Trash2 size={18}/>
            Clear

          </button>

        </div>

        <p className={`text-sm mt-4 ${muted}`}>

          Hold a static sign until it is added.
          Remove your hand briefly before repeating
          the same letter.

        </p>

        {message && (

          <p className={`mt-3 text-sm ${muted}`}>
            {message}
          </p>

        )}

      </section>

    </div>
  )
}
