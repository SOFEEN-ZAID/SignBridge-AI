
import { useState, useEffect } from 'react'

import {
  Settings,
  Globe,
  Sun,
  Moon,
  Camera,
  Server,
  Brain,
  RefreshCw,
  Info,
  Shield,
  CheckCircle,
  AlertCircle,
  RotateCcw
} from 'lucide-react'

const API = 'http://127.0.0.1:8000'

export default function SettingsPage({

  dark,
  setDark,

  language,
  setLanguage

}) {

  const [health, setHealth] = useState(null)

  const [models, setModels] = useState(null)

  const [recognition, setRecognition] =
    useState(null)

  const [devices, setDevices] = useState([])

  const [loading, setLoading] = useState(true)

  const [refresh, setRefresh] = useState(0)

  const [message, setMessage] = useState('')

  const panel = dark
    ? 'bg-slate-900 border-slate-800'
    : 'bg-white border-slate-200'

  const muted = dark
    ? 'text-slate-400'
    : 'text-slate-500'


  useEffect(() => {

    let cancelled = false

    async function getData(path) {

      try {

        const response = await fetch(
          `${API}${path}`,
          {
            signal: AbortSignal.timeout(10000),
            cache: 'no-store'
          }
        )

        if (!response.ok) return null

        return await response.json()

      } catch {

        return null
      }
    }

    async function loadStatus() {

      const [
        healthResult,
        modelsResult,
        recognitionResult
      ] = await Promise.all([

        getData('/api/health'),

        getData('/api/models'),

        getData('/api/recognition/status')

      ])

      if (cancelled) return

      setHealth(healthResult)

      setModels(modelsResult)

      setRecognition(recognitionResult)

      setLoading(false)
    }

    loadStatus()

    return () => {

      cancelled = true
    }

  }, [refresh])


  useEffect(() => {

    let cancelled = false

    async function loadCameras() {

      try {

        const list =
          await navigator.mediaDevices
            .enumerateDevices()

        if (!cancelled) {

          setDevices(
            list.filter(
              item => item.kind === 'videoinput'
            )
          )
        }

      } catch {

        if (!cancelled) setDevices([])
      }
    }

    loadCameras()

    return () => {

      cancelled = true
    }

  }, [refresh])


  function resetPreferences() {

    if (!window.confirm(
      'Restore default language and appearance?'
    )) return

    setLanguage('ASL')

    setDark(true)

    setMessage(
      'Default preferences restored.'
    )
  }


  const modelList = Array.isArray(models)
    ? models
    : Array.isArray(models?.models)
      ? models.models
      : []


  return (

    <div className="space-y-6">

      <div>

        <h1 className="text-3xl font-bold
          flex items-center gap-3">

          <Settings className="text-cyan-500"/>

          Application Settings

        </h1>

        <p className={`mt-2 ${muted}`}>

          Manage preferences and monitor
          SignBridge AI system information.

        </p>

      </div>


      {/* LANGUAGE PREFERENCES */}

      <section className={`border rounded-2xl
        p-6 ${panel}`}>

        <h2 className="text-xl font-semibold
          flex items-center gap-3">

          <Globe className="text-cyan-500"/>

          Language Preferences

        </h2>

        <p className={`mt-3 text-sm ${muted}`}>

          Choose your preferred sign language.

        </p>

        <div className="grid grid-cols-1
          md:grid-cols-2 gap-4 mt-5">

          {[
            [
              'ASL',
              'American Sign Language',
              '24 static letters and dynamic J/Z'
            ],
            [
              'ISL',
              'Indian Sign Language',
              '26 trained alphabet classes'
            ]
          ].map(([value, title, description]) => (

            <button
              key={value}
              onClick={() => {

                setLanguage(value)

                setMessage(
                  'Language preference updated.'
                )
              }}
              className={`p-5 rounded-xl border
                text-left ${
                  language === value
                    ? 'border-cyan-500 bg-cyan-500/10'
                    : 'border-slate-500/20'
                }`}
            >

              <h3 className="text-2xl
                font-bold text-cyan-500">

                {value}

              </h3>

              <p className="font-medium mt-2">

                {title}

              </p>

              <p className={`text-sm mt-2 ${muted}`}>

                {description}

              </p>

              {language === value && (

                <p className="text-emerald-500
                  text-sm mt-3">

                  Selected

                </p>

              )}

            </button>

          ))}

        </div>

      </section>


      {/* APPEARANCE */}

      <section className={`border rounded-2xl
        p-6 ${panel}`}>

        <h2 className="text-xl font-semibold">

          Appearance

        </h2>

        <div className="grid grid-cols-2 gap-4 mt-5">

          <button
            onClick={() => {

              setDark(true)

              setMessage('Dark mode selected.')
            }}
            className={`p-5 rounded-xl border ${
              dark
                ? 'border-cyan-500'
                : 'border-slate-500/20'
            } bg-slate-950 text-white`}
          >

            <Moon className="mx-auto text-cyan-400"/>

            <p className="mt-3 font-semibold">

              Dark Mode

            </p>

          </button>

          <button
            onClick={() => {

              setDark(false)

              setMessage('Light mode selected.')
            }}
            className={`p-5 rounded-xl border ${
              !dark
                ? 'border-cyan-500'
                : 'border-slate-500/20'
            } bg-white text-slate-900`}
          >

            <Sun className="mx-auto text-amber-500"/>

            <p className="mt-3 font-semibold">

              Light Mode

            </p>

          </button>

        </div>

      </section>


      {/* CAMERA INFORMATION */}

      <section className={`border rounded-2xl
        p-6 ${panel}`}>

        <h2 className="text-xl font-semibold
          flex items-center gap-3">

          <Camera className="text-cyan-500"/>

          Camera Devices

        </h2>

        <div className="space-y-3 mt-5">

          {devices.map((device, index) => (

            <div
              key={device.deviceId || index}
              className="flex items-center gap-3
                bg-slate-500/5 rounded-xl p-4"
            >

              <Camera size={20}/>

              <span>

                {device.label ||
                  `Camera ${index + 1}`}

              </span>

            </div>

          ))}

          {!devices.length && (

            <p className={muted}>

              No camera devices listed.
              Check your browser permissions.

            </p>

          )}

        </div>

        <p className={`text-sm mt-4 ${muted}`}>

          Select your laptop or Camo camera
          inside Live Recognition or Learning Lab.
          Camera access is not started on this page.

        </p>

      </section>


      {/* BACKEND STATUS */}

      <section className={`border rounded-2xl
        p-6 ${panel}`}>

        <div className="flex justify-between
          items-center gap-3">

          <h2 className="text-xl font-semibold
            flex items-center gap-3">

            <Server className="text-cyan-500"/>

            Backend Connection

          </h2>

          <button
            onClick={() => {

              setLoading(true)

              setRefresh(value => value + 1)
            }}
            className="p-3 bg-slate-500/10
              rounded-xl"
            aria-label="Refresh backend status"
          >

            <RefreshCw
              size={20}
              className={
                loading ? 'animate-spin' : ''
              }
            />

          </button>

        </div>

        <div className="space-y-4 mt-5">

          {[
            ['FastAPI Backend', !!health],
            ['Recognition API', !!recognition],
            ['Model Information API', !!models]
          ].map(([name, online]) => (

            <div
              key={name}
              className="flex justify-between
                items-center gap-3 py-3
                border-b border-slate-500/10"
            >

              <span>{name}</span>

              <span className={`flex items-center
                gap-2 text-sm ${
                  online
                    ? 'text-emerald-500'
                    : 'text-amber-500'
                }`}>

                {online
                  ? <CheckCircle size={18}/>
                  : <AlertCircle size={18}/>}

                {loading
                  ? 'Checking'
                  : online
                    ? 'Responding'
                    : 'Unavailable'}

              </span>

            </div>

          ))}

          <p className={`text-sm ${muted}`}>

            API Address: {API}

          </p>

          <a
            href={`${API}/docs`}
            target="_blank"
            rel="noreferrer"
            className="inline-block px-4 py-3
              rounded-xl bg-cyan-500/10
              text-cyan-500"
          >

            Open API Documentation

          </a>

        </div>

      </section>


      {/* MODEL INFORMATION */}

      <section className={`border rounded-2xl
        p-6 ${panel}`}>

        <h2 className="text-xl font-semibold
          flex items-center gap-3">

          <Brain className="text-purple-500"/>

          Model Availability

        </h2>

        <p className={`text-sm mt-3 ${muted}`}>

          Model file information reported
          by the Python backend.

        </p>

        <div className="space-y-3 mt-5">

          {modelList.map((item, index) => {

            const available =
              item.available ??
              item.exists ??
              item.ready

            return (

              <div
                key={index}
                className="flex justify-between
                  items-center gap-3
                  bg-slate-500/5 p-4 rounded-xl"
              >

                <span className="text-sm">

                  {item.name ||
                    item.model ||
                    item.filename ||
                    `Model ${index + 1}`}

                </span>

                <span className={`text-xs ${
                  available === true
                    ? 'text-emerald-500'
                    : 'text-amber-500'
                }`}>

                  {available === true
                    ? 'Files available'
                    : available === false
                      ? 'Files unavailable'
                      : 'See API details'}

                </span>

              </div>

            )
          })}

          {!modelList.length && (

            <p className={muted}>

              No model list available.

            </p>

          )}

        </div>

        {models && (

          <details className="mt-5">

            <summary className="cursor-pointer
              text-cyan-500 text-sm">

              View complete model information

            </summary>

            <pre className="mt-3 p-4 rounded-xl
              bg-slate-500/10 overflow-auto
              max-h-80 text-xs">

              {JSON.stringify(models, null, 2)}

            </pre>

          </details>

        )}

        <p className={`text-xs mt-4 ${muted}`}>

          File availability does not confirm
          successful model loading or accuracy.

        </p>

      </section>


      {/* PRIVACY */}

      <section className={`border rounded-2xl
        p-6 ${panel}`}>

        <h2 className="text-xl font-semibold
          flex items-center gap-3">

          <Shield className="text-emerald-500"/>

          Data and Privacy

        </h2>

        <div className={`space-y-3 mt-4
          text-sm ${muted}`}>

          <p>

            Camera frames are sent to the local
            Python recognition backend.

          </p>

          <p>

            Saved sentences and learning progress
            are stored in the local SQLite database.

          </p>

          <p>

            Language and appearance preferences
            are saved in your browser.

          </p>

          <p>

            Do not publish your personal database
            or camera training images publicly.

          </p>

        </div>

      </section>


      {/* ABOUT APPLICATION */}

      <section className={`border rounded-2xl
        p-6 ${panel}`}>

        <h2 className="text-xl font-semibold
          flex items-center gap-3">

          <Info className="text-cyan-500"/>

          About SignBridge AI Pro

        </h2>

        <div className="mt-5">

          {[
            ['Application', 'SignBridge AI Pro'],
            ['Version', '1.0.0'],
            ['Frontend', 'React + Vite'],
            ['Backend', 'Python + FastAPI'],
            ['Database', 'SQLite'],
            ['Computer Vision', 'OpenCV + MediaPipe'],
            ['Machine Learning', 'Random Forest'],
            ['Deep Learning', 'TensorFlow + CNN + LSTM'],
            ['Visualization', 'Recharts'],
            ['Learning Assistant', 'Rule-based personalization']
          ].map(([name, value]) => (

            <div
              key={name}
              className="flex justify-between
                gap-4 py-3 text-sm
                border-b border-slate-500/10"
            >

              <span className={muted}>

                {name}

              </span>

              <span className="font-medium
                text-right">

                {value}

              </span>

            </div>

          ))}

        </div>

      </section>


      {/* RESET PREFERENCES */}

      <section className={`border rounded-2xl
        p-6 ${panel}`}>

        <h2 className="text-xl font-semibold">

          Reset Preferences

        </h2>

        <p className={`text-sm mt-3 ${muted}`}>

          Restore default language and theme.
          Saved history and learning progress
          will not be deleted.

        </p>

        <button
          onClick={resetPreferences}
          className="mt-5 px-5 py-3 rounded-xl
            bg-amber-500/10 text-amber-500
            flex items-center gap-2"
        >

          <RotateCcw size={18}/>

          Restore Defaults

        </button>

        {message && (

          <p className="text-emerald-500
            text-sm mt-4">

            {message}

          </p>

        )}

      </section>

    </div>

  )
}
