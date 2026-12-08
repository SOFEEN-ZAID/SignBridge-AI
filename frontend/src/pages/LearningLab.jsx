
import { useState, useEffect, useRef } from 'react'

import {
  Camera,
  CameraOff,
  Brain,
  Target,
  Trophy,
  Zap,
  Flame,
  RefreshCw,
  Send,
  Volume2,
  BookOpen,
  CheckCircle,
  Activity
} from 'lucide-react'

const API = 'http://127.0.0.1:8000/api/learning'

async function request(path, method = 'GET', body) {

  const options = {
    method,
    signal: AbortSignal.timeout(30000)
  }

  if (body instanceof FormData) {

    options.body = body

  } else if (body !== undefined) {

    options.headers = {
      'Content-Type': 'application/json'
    }

    options.body = JSON.stringify(body)
  }

  const response = await fetch(
    `${API}${path}`,
    options
  )

  const result = await response.json()

  if (!response.ok || result.success === false) {

    throw new Error(
      typeof result.detail === 'string'
        ? result.detail
        : 'Learning API request failed.'
    )
  }

  return result
}


function LearningWorkspace({
  language,
  dark
}) {

  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const streamRef = useRef(null)

  const mountedRef = useRef(true)
  const generationRef = useRef(0)
  const pendingRef = useRef(Promise.resolve())

  const [active, setActive] = useState(false)
  const [busy, setBusy] = useState(false)

  const [difficulty, setDifficulty] =
    useState('BEGINNER')

  const [statistics, setStatistics] =
    useState(null)

  const [progress, setProgress] = useState([])
  const [recommendations, setRecommendations] =
    useState([])

  const [prediction, setPrediction] =
    useState(null)

  const [attempt, setAttempt] = useState(null)

  const [awaitingRelease, setAwaitingRelease] =
    useState(true)

  const [devices, setDevices] = useState([])
  const [deviceId, setDeviceId] = useState('')

  const [mirror, setMirror] = useState(true)

  const [error, setError] = useState('')

  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [asking, setAsking] = useState(false)

  const [loopVersion, setLoopVersion] =
    useState(0)

  const panel = dark
    ? 'bg-slate-900 border-slate-800'
    : 'bg-white border-slate-200'

  const muted = dark
    ? 'text-slate-400'
    : 'text-slate-500'

  const buttonStyle =
    'px-4 py-3 rounded-xl bg-slate-500/10 disabled:opacity-40'

  // Serialize backend operations.

  function enqueue(task) {

    const next = pendingRef.current
      .catch(() => {})
      .then(task)

    pendingRef.current = next

    return next
  }

  // Update dashboard from backend response.

  function applyState(result) {

    if (!mountedRef.current) return

    if (result.statistics) {
      setStatistics(result.statistics)
    }

    if (result.progress) {
      setProgress(result.progress)
    }

    if (result.recommendations) {
      setRecommendations(result.recommendations)
    }

    if (result.awaiting_release !== undefined) {

      setAwaitingRelease(
        result.awaiting_release
      )
    }
  }

  // Find available cameras.

  async function loadCameras() {

    try {

      const list =
        await navigator.mediaDevices.enumerateDevices()

      if (mountedRef.current) {

        setDevices(
          list.filter(
            item => item.kind === 'videoinput'
          )
        )
      }

    } catch {
      // Camera permissions may be required.
    }
  }

  // Release camera resources.

  function releaseCamera() {

    streamRef.current?.getTracks().forEach(
      track => track.stop()
    )

    streamRef.current = null

    if (videoRef.current) {
      videoRef.current.srcObject = null
    }
  }

  useEffect(() => {

    mountedRef.current = true

    loadCameras()

    return () => {

      mountedRef.current = false

      generationRef.current += 1

      const hadCamera = !!streamRef.current

      releaseCamera()

      if (hadCamera) {

        enqueue(() =>
          request('/stop', 'POST')
        ).catch(() => {})
      }
    }

  }, [])

  // Start practice.

  async function startPractice() {

    if (busy || active) return

    setBusy(true)
    setError('')
    setAttempt(null)
    setPrediction(null)

    const generation = ++generationRef.current

    let sessionStarted = false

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

        constraints.deviceId = {
          exact: deviceId
        }
      }

      const stream =
        await navigator.mediaDevices.getUserMedia({
          video: constraints,
          audio: false
        })

      if (
        !mountedRef.current ||
        generation !== generationRef.current
      ) {

        stream.getTracks().forEach(
          track => track.stop()
        )

        return
      }

      streamRef.current = stream

      videoRef.current.srcObject = stream

      const result = await enqueue(() =>
        request('/start', 'POST', {
          language,
          difficulty
        })
      )

      sessionStarted = true

      if (
        !mountedRef.current ||
        generation !== generationRef.current
      ) {
        return
      }

      applyState(result)

      setMessages([])

      setActive(true)

      loadCameras()

    } catch (err) {

      releaseCamera()

      if (sessionStarted) {

        await enqueue(() =>
          request('/stop', 'POST')
        ).catch(() => {})
      }

      if (mountedRef.current) {

        setError(err.message)
      }

    } finally {

      if (mountedRef.current) {

        setBusy(false)
      }
    }
  }

  // Stop practice.

  async function stopPractice() {

    generationRef.current += 1

    setActive(false)
    setBusy(true)

    releaseCamera()

    setPrediction(null)

    try {

      const result = await enqueue(() =>
        request('/stop', 'POST')
      )

      applyState(result)

    } catch (err) {

      setError(err.message)

    } finally {

      if (mountedRef.current) {
        setBusy(false)
      }
    }
  }

  // Change target, difficulty or practice mode.

  async function performAction(path, body) {

    if (!active || busy) return

    generationRef.current += 1

    setBusy(true)
    setError('')
    setPrediction(null)
    setAttempt(null)

    try {

      const result = await enqueue(() =>
        request(path, 'POST', body)
      )

      applyState(result)

      if (result.statistics?.difficulty) {

        setDifficulty(
          result.statistics.difficulty
        )
      }

    } catch (err) {

      setError(err.message)

    } finally {

      if (mountedRef.current) {

        setBusy(false)

        setLoopVersion(value => value + 1)
      }
    }
  }

  // Continuous camera evaluation.

  useEffect(() => {

    if (!active || busy) return

    let cancelled = false
    let timer = null

    const generation = generationRef.current

    function valid() {

      return (
        !cancelled &&
        mountedRef.current &&
        generation === generationRef.current
      )
    }

    function schedule(delay = 80) {

      if (valid()) {

        timer = setTimeout(
          evaluateFrame,
          delay
        )
      }
    }

    async function evaluateFrame() {

      if (!valid()) return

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

        canvas.getContext('2d').drawImage(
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

        if (!valid()) return

        if (!blob) {

          schedule(100)
          return
        }

        const form = new FormData()

        form.append(
          'image',
          blob,
          'practice.jpg'
        )

        const result = await enqueue(() => {

          if (!valid()) return null

          return request(
            '/evaluate',
            'POST',
            form
          )
        })

        if (!valid() || !result) return

        applyState(result)

        setPrediction(result.prediction)

        setError('')

        if (result.attempt) {

          setAttempt(result.attempt)
        }

        const elapsed =
          performance.now() - started

        schedule(
          Math.max(0, 80 - elapsed)
        )

      } catch (err) {

        if (!valid()) return

        setError(err.message)

        setPrediction(null)

        schedule(1000)
      }
    }

    schedule(0)

    return () => {

      cancelled = true

      clearTimeout(timer)
    }

  }, [active, busy, loopVersion])

  // Smart Learning Assistant.

  async function askAssistant(text = question) {

    const value = text.trim()

    if (!value || asking || !active || busy) return

    setAsking(true)

    setQuestion('')

    setMessages(previous => [

      ...previous,

      {
        role: 'user',
        text: value
      }

    ])

    try {

      const result = await request(
        '/assistant',
        'POST',
        {
          question: value
        }
      )

      if (!mountedRef.current) return

      setMessages(previous => [

        ...previous,

        {
          role: 'assistant',
          text: result.answer
        }

      ])

    } catch (err) {

      if (mountedRef.current) {

        setMessages(previous => [

          ...previous,

          {
            role: 'assistant',
            text: 'Error: ' + err.message
          }

        ])
      }

    } finally {

      if (mountedRef.current) {

        setAsking(false)
      }
    }
  }

  // Speak assistant response.

  function speak(text) {

    if (
      !text ||
      !('speechSynthesis' in window)
    ) return

    window.speechSynthesis.cancel()

    const speech =
      new SpeechSynthesisUtterance(text)

    speech.lang = 'en-IN'
    speech.rate = 0.9

    window.speechSynthesis.speak(speech)
  }

  const stats = statistics || {}

  const confidence = Math.max(
    0,
    Math.min(
      100,
      Number(prediction?.confidence) || 0
    )
  )

  const cards = [

    {
      label: 'Level',
      value: stats.level || 1,
      icon: Trophy,
      color: 'text-amber-500'
    },

    {
      label: 'Session XP',
      value: stats.session_xp || 0,
      icon: Zap,
      color: 'text-cyan-500'
    },

    {
      label: 'Practice Accuracy',
      value: stats.total_attempts
        ? `${stats.accuracy}%`
        : '--',
      icon: Target,
      color: 'text-emerald-500'
    },

    {
      label: 'Current Streak',
      value: stats.streak || 0,
      icon: Flame,
      color: 'text-orange-500'
    }
  ]

  return (

    <div className="space-y-6">

      {/* HEADER */}

      <div>

        <h1 className="text-3xl font-bold">

          Smart Learning Lab

        </h1>

        <p className={`mt-2 ${muted}`}>

          AI-powered alphabet practice for {language}

        </p>

      </div>

      {/* STATISTICS */}

      <div className="grid grid-cols-2
        xl:grid-cols-4 gap-4">

        {cards.map(item => {

          const Icon = item.icon

          return (

            <div
              key={item.label}
              className={`border rounded-2xl
                p-5 ${panel}`}
            >

              <Icon className={item.color}/>

              <p className={`mt-3 text-sm ${muted}`}>

                {item.label}

              </p>

              <h2 className="text-3xl font-bold mt-2">

                {item.value}

              </h2>

            </div>

          )
        })}

      </div>

      {/* XP PROGRESS */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <div className="flex justify-between mb-3">

          <span className="font-semibold">

            Level {stats.level || 1}

          </span>

          <span className="text-cyan-500">

            {stats.xp_to_next_level || 100}
            {' '}XP to next level

          </span>

        </div>

        <div className="h-3 rounded-full
          bg-slate-500/20 overflow-hidden">

          <div
            className="h-full bg-cyan-500
              rounded-full transition-all"
            style={{
              width: `${(stats.session_xp || 0) % 100}%`
            }}
          />

        </div>

      </section>

      {/* CAMERA AND CHALLENGE */}

      <div className="grid grid-cols-1
        xl:grid-cols-3 gap-6">

        <section className={`xl:col-span-2
          border rounded-2xl p-5 ${panel}`}>

          <h2 className="font-semibold mb-4
            flex items-center gap-2">

            <Camera className="text-cyan-500"/>

            Practice Camera

          </h2>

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

                <CameraOff size={56}/>

                <p className="mt-4">

                  {busy
                    ? 'Connecting...'
                    : 'Start a practice session'}

                </p>

              </div>

            )}

            {active && (

              <div className="absolute top-3 left-3
                bg-black/70 text-white rounded-lg
                px-3 py-2 text-sm">

                {language} | Random Forest

              </div>

            )}

          </div>

          {error && (

            <p className="text-red-500 mt-3">

              {error}

            </p>

          )}

          <div className="grid grid-cols-1
            md:grid-cols-2 gap-4 mt-4">

            <div>

              <label className={`text-sm ${muted}`}>

                Camera

              </label>

              <select
                value={deviceId}
                disabled={active || busy}
                onChange={e =>
                  setDeviceId(e.target.value)
                }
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

                    {device.label ||
                      `Camera ${index + 1}`}

                  </option>

                ))}

              </select>

            </div>

            <div>

              <label className={`text-sm ${muted}`}>

                Difficulty

              </label>

              <select
                value={difficulty}
                disabled={busy}
                onChange={e => {

                  const value = e.target.value

                  if (active) {

                    performAction('/difficulty', {
                      difficulty: value
                    })

                  } else {

                    setDifficulty(value)
                  }
                }}
                className={`w-full mt-2 p-3 border
                  rounded-xl ${panel}`}
              >

                <option value="BEGINNER">

                  Beginner

                </option>

                <option value="INTERMEDIATE">

                  Intermediate

                </option>

                <option value="ADVANCED">

                  Advanced

                </option>

              </select>

            </div>

          </div>

          <div className="flex flex-wrap gap-3 mt-5">

            <button
              onClick={startPractice}
              disabled={active || busy}
              className="bg-cyan-500 text-slate-950
                font-semibold rounded-xl px-4 py-3
                disabled:opacity-40"
            >

              Start Practice

            </button>

            <button
              onClick={stopPractice}
              disabled={!active || busy}
              className="bg-red-500/10 text-red-500
                rounded-xl px-4 py-3
                disabled:opacity-40"
            >

              Stop Practice

            </button>

            <button
              onClick={() =>
                setMirror(value => !value)
              }
              className={buttonStyle}
            >

              Mirror: {mirror ? 'ON' : 'OFF'}

            </button>

          </div>

        </section>

        {/* TARGET CHALLENGE */}

        <section className={`border rounded-2xl
          p-5 space-y-5 ${panel}`}>

          <h2 className="font-semibold
            flex items-center gap-2">

            <Target className="text-cyan-500"/>

            Current Challenge

          </h2>

          <div className="bg-cyan-500/5
            rounded-xl p-6 text-center">

            <p className={muted}>

              Show this sign

            </p>

            <h2 className="text-7xl font-bold
              text-cyan-500 mt-4">

              {stats.target_sign || '--'}

            </h2>

            <p className={`text-sm mt-3 ${muted}`}>

              {stats.recommendation_reason ||
                'Start practice to begin'}

            </p>

          </div>

          <div className="text-center">

            <p className={muted}>

              AI Detected Sign

            </p>

            <h2 className="text-4xl font-bold mt-2">

              {prediction?.accepted
                ? prediction.sign
                : '--'}

            </h2>

          </div>

          <div>

            <div className="flex justify-between
              text-sm mb-2">

              <span>Confidence</span>

              <span>{confidence.toFixed(1)}%</span>

            </div>

            <div className="h-3 bg-slate-500/20
              rounded-full overflow-hidden">

              <div
                className="h-full bg-emerald-500
                  rounded-full"
                style={{
                  width: `${confidence}%`
                }}
              />

            </div>

          </div>

          <div className="space-y-3 text-sm">

            <p>

              Hands detected:
              {' '}{prediction?.hands_detected || 0}

            </p>

            <p>

              Required confidence:
              {' '}{stats.confidence_threshold || '--'}%

            </p>

            <p>

              Hold time:
              {' '}{stats.hold_time || '--'} seconds

            </p>

          </div>

          <div className="bg-amber-500/10
            text-amber-500 rounded-xl p-3 text-sm">

            {!active
              ? 'Start practice to begin.'
              : awaitingRelease
                ? 'Remove your hand briefly, then show the target sign.'
                : prediction?.status ||
                  'Waiting for prediction...'}

          </div>

          {attempt && (

            <div className={`rounded-xl p-4 ${
              attempt.correct
                ? 'bg-emerald-500/10 text-emerald-500'
                : 'bg-amber-500/10 text-amber-500'
            }`}>

              {attempt.feedback}

            </div>

          )}

          <button
            onClick={() => performAction('/next')}
            disabled={!active || busy}
            className="w-full bg-cyan-500
              text-slate-950 font-semibold
              rounded-xl py-3 disabled:opacity-40"
          >

            Next Challenge

          </button>

          <button
            onClick={() =>
              performAction('/personalized')
            }
            disabled={!active || busy}
            className={`w-full ${buttonStyle}`}
          >

            Personalized:
            {' '}{stats.personalized ? 'ON' : 'OFF'}

          </button>

          <button
            onClick={() => {

              if (window.confirm(
                'Reset current session XP and statistics?'
              )) {

                performAction('/reset')
              }
            }}
            disabled={!active || busy}
            className={`w-full ${buttonStyle}`}
          >

            Reset Session

          </button>

        </section>

      </div>

      {/* PRACTICE STATISTICS */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <h2 className="font-semibold mb-4">

          Session Statistics

        </h2>

        <div className="grid grid-cols-2
          md:grid-cols-4 gap-4">

          {[
            ['Attempts', stats.total_attempts || 0],
            ['Correct', stats.correct_attempts || 0],
            ['Incorrect', stats.incorrect_attempts || 0],
            ['Best Streak', stats.best_streak || 0]
          ].map(([label, value]) => (

            <div
              key={label}
              className="bg-slate-500/5
                rounded-xl p-4"
            >

              <p className={`text-sm ${muted}`}>

                {label}

              </p>

              <h3 className="text-2xl font-bold mt-2">

                {value}

              </h3>

            </div>

          ))}

        </div>

      </section>

      {/* ALPHABET PROGRESS */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <h2 className="font-semibold
          flex items-center gap-2">

          <BookOpen className="text-cyan-500"/>

          Alphabet Progress

        </h2>

        <p className={`text-sm mt-2 ${muted}`}>

          Click any letter to practice it.

        </p>

        <div className="grid grid-cols-4
          sm:grid-cols-6 xl:grid-cols-8
          gap-3 mt-5">

          {progress.map(item => (

            <button
              key={item.sign}
              disabled={!active || busy}
              onClick={() =>
                performAction('/target', {
                  sign: item.sign
                })
              }
              title={item.status}
              className={`rounded-xl p-3 border
                border-slate-500/10 ${
                  item.status === 'STRONG'
                    ? 'bg-emerald-500/10 text-emerald-500'
                    : item.status === 'NEEDS PRACTICE'
                      ? 'bg-amber-500/10 text-amber-500'
                      : item.status === 'UNPRACTICED'
                        ? 'bg-slate-500/5'
                        : 'bg-cyan-500/10 text-cyan-500'
                } ${
                  stats.target_sign === item.sign
                    ? 'ring-2 ring-cyan-500'
                    : ''
                }`}
            >

              <div className="text-2xl font-bold">

                {item.sign}

              </div>

              <div className="text-xs mt-1">

                {item.attempts
                  ? `${item.accuracy}%`
                  : 'New'}

              </div>

            </button>

          ))}

        </div>

        {!progress.length && (

          <p className={muted}>

            Start practice to load your saved progress.

          </p>

        )}

      </section>

      {/* RECOMMENDATIONS AND ACHIEVEMENTS */}

      <div className="grid grid-cols-1
        lg:grid-cols-2 gap-6">

        <section className={`border rounded-2xl
          p-5 ${panel}`}>

          <h2 className="font-semibold
            flex items-center gap-2 mb-4">

            <Brain className="text-purple-500"/>

            Recommended Practice

          </h2>

          <div className="space-y-3">

            {recommendations.map(item => (

              <button
                key={item.sign}
                disabled={!active || busy}
                onClick={() =>
                  performAction('/target', {
                    sign: item.sign
                  })
                }
                className="w-full text-left
                  flex items-center gap-4
                  bg-slate-500/5 rounded-xl p-4"
              >

                <span className="text-2xl
                  font-bold text-cyan-500">

                  {item.sign}

                </span>

                <span className="flex-1">

                  {item.reason}

                </span>

              </button>

            ))}

          </div>

          {!recommendations.length && (

            <p className={muted}>

              Recommendations will appear here.

            </p>

          )}

        </section>

        <section className={`border rounded-2xl
          p-5 ${panel}`}>

          <h2 className="font-semibold
            flex items-center gap-2 mb-4">

            <Trophy className="text-amber-500"/>

            Session Achievements

          </h2>

          {stats.achievements?.length ? (

            <div className="space-y-3">

              {stats.achievements.map(item => (

                <div
                  key={item}
                  className="flex items-center gap-3
                    bg-amber-500/10 text-amber-500
                    rounded-xl p-4"
                >

                  <CheckCircle size={20}/>

                  {item}

                </div>

              ))}

            </div>

          ) : (

            <p className={muted}>

              Complete practice challenges to earn
              achievements.

            </p>

          )}

        </section>

      </div>

      {/* SMART LEARNING ASSISTANT */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <h2 className="text-xl font-semibold
          flex items-center gap-2">

          <Brain className="text-purple-500"/>

          Smart Learning Assistant

        </h2>

        <p className={`text-sm mt-2 ${muted}`}>

          Personalized guidance based on your
          saved practice results.

        </p>

        <div className="flex flex-wrap gap-2 mt-4">

          {[
            'What should I practice next?',
            'What are my weak letters?',
            'What is my accuracy?',
            'Which difficulty should I choose?',
            'Show my achievements'
          ].map(text => (

            <button
              key={text}
              disabled={!active || asking || busy}
              onClick={() => askAssistant(text)}
              className="bg-purple-500/10
                text-purple-500 rounded-xl
                px-3 py-2 text-sm
                disabled:opacity-40"
            >

              {text}

            </button>

          ))}

        </div>

        <div className="mt-5 min-h-48 max-h-96
          overflow-y-auto bg-slate-500/5
          rounded-xl p-4 space-y-4">

          {!messages.length && (

            <p className={muted}>

              Start a session and ask a question
              about your learning progress.

            </p>

          )}

          {messages.map((item, index) => (

            <div
              key={index}
              className={`rounded-xl p-4 ${
                item.role === 'user'
                  ? 'bg-cyan-500/10 ml-8'
                  : 'bg-purple-500/10 mr-8'
              }`}
            >

              <p className="text-sm font-semibold mb-2">

                {item.role === 'user'
                  ? 'You'
                  : 'Learning Assistant'}

              </p>

              <p className="whitespace-pre-wrap">

                {item.text}

              </p>

              {item.role === 'assistant' && (

                <button
                  onClick={() => speak(item.text)}
                  className="mt-3 text-purple-500"
                  aria-label="Speak assistant response"
                >

                  <Volume2 size={18}/>

                </button>

              )}

            </div>

          ))}

          {asking && (

            <p className="text-purple-500">

              Preparing your recommendations...

            </p>

          )}

        </div>

        <form
          onSubmit={e => {

            e.preventDefault()

            askAssistant()
          }}
          className="flex gap-3 mt-4"
        >

          <input
            value={question}
            onChange={e =>
              setQuestion(e.target.value)
            }
            maxLength={500}
            placeholder="Ask about your progress..."
            className="flex-1 min-w-0
              bg-slate-500/5 border
              border-slate-500/20
              rounded-xl p-4 outline-none
              focus:border-purple-500"
          />

          <button
            type="submit"
            disabled={
              !active ||
              asking ||
              busy ||
              !question.trim()
            }
            className="bg-purple-600 text-white
              rounded-xl px-5
              disabled:opacity-40"
            aria-label="Send question"
          >

            <Send size={20}/>

          </button>

        </form>

      </section>

      <p className={`text-sm ${muted}`}>

        Practice results measure agreement with the
        AI recognition model. They are not a formal
        sign language proficiency assessment.

      </p>

    </div>
  )
}


export default function LearningLab({
  language = 'ASL',
  dark = true
}) {

  return (

    <LearningWorkspace
      key={language}
      language={language}
      dark={dark}
    />

  )
}
