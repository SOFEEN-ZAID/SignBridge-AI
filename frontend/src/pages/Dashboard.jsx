
import { useState, useEffect } from 'react'

import {
  Camera,
  BookOpen,
  Brain,
  Database,
  Globe,
  Activity,
  ArrowRight,
  BarChart3,
  History,
  RefreshCw,
  CheckCircle,
  AlertCircle,
  Hand
} from 'lucide-react'

const API = 'http://127.0.0.1:8000'

export default function Dashboard({
  dark = true,
  language = 'ASL',
  navigate
}) {

  const [data, setData] = useState(null)
  const [checks, setChecks] = useState({})
  const [loading, setLoading] = useState(true)
  const [refresh, setRefresh] = useState(0)

  const panel = dark
    ? 'bg-slate-900 border-slate-800'
    : 'bg-white border-slate-200'

  const muted = dark
    ? 'text-slate-400'
    : 'text-slate-500'

  useEffect(() => {

    let cancelled = false
    let timer

    async function check(path) {

      try {

        const response = await fetch(
          `${API}${path}`,
          {
            signal: AbortSignal.timeout(15000),
            cache: 'no-store'
          }
        )

        if (!response.ok) return null

        return await response.json()

      } catch {

        return null
      }
    }

    async function loadDashboard() {

      const [
        health,
        recognition,
        history,
        learning,
        analytics
      ] = await Promise.all([

        check('/api/health'),

        check('/api/recognition/status'),

        check('/api/history/statistics'),

        check('/api/learning/status'),

        check('/api/analytics/dashboard')

      ])

      if (cancelled) return

      setChecks({

        backend: !!health,

        recognition: !!recognition,

        database: !!history,

        learning: !!learning,

        analytics: !!analytics

      })

      if (analytics) {

        setData(analytics)
      }

      setLoading(false)

      timer = setTimeout(
        loadDashboard,
        30000
      )
    }

    loadDashboard()

    return () => {

      cancelled = true
      clearTimeout(timer)
    }

  }, [refresh])


  const datasets = data?.datasets || []

  const models = data?.models || []

  const totalImages = datasets.reduce(
    (sum, item) =>
      sum + item.total_images,
    0
  )

  const totalClasses = datasets.reduce(
    (sum, item) =>
      sum + item.classes,
    0
  )

  const evaluatedModels = models.filter(
    item => typeof item.accuracy === 'number'
  ).length

  const totalAttempts =
    (data?.ASL?.learning_attempts || 0) +
    (data?.ISL?.learning_attempts || 0)

  const totalSentences =
    (data?.ASL?.total_sentences || 0) +
    (data?.ISL?.total_sentences || 0)

  const cards = [

    {
      title: 'Dataset Images',
      value: data
        ? totalImages.toLocaleString()
        : '--',
      icon: Database,
      color: 'text-cyan-500'
    },

    {
      title: 'Alphabet Classes',
      value: data ? totalClasses : '--',
      icon: Hand,
      color: 'text-purple-500'
    },

    {
      title: 'Evaluated Models',
      value: data ? evaluatedModels : '--',
      icon: Brain,
      color: 'text-emerald-500'
    },

    {
      title: 'Supported Languages',
      value: 'ASL + ISL',
      icon: Globe,
      color: 'text-amber-500'
    }

  ]

  const features = [

    {
      title: 'Live Recognition',
      description:
        'Recognize alphabet signs using your camera, build sentences and convert text into speech.',
      icon: Camera,
      color: 'text-cyan-500'
    },

    {
      title: 'Learning Lab',
      description:
        'Practice signs with automatic evaluation, XP, challenges and personalized recommendations.',
      icon: BookOpen,
      color: 'text-purple-500'
    },

    {
      title: 'Analytics',
      description:
        'Explore model evaluation results, datasets and saved learning statistics.',
      icon: BarChart3,
      color: 'text-emerald-500'
    },

    {
      title: 'History',
      description:
        'View, search, speak and export your saved sentences.',
      icon: History,
      color: 'text-amber-500'
    }

  ]

  const services = [

    ['FastAPI Backend', checks.backend],

    ['Recognition API', checks.recognition],

    ['SQLite History API', checks.database],

    ['Learning Engine API', checks.learning],

    ['Analytics Engine API', checks.analytics]

  ]


  return (

    <div className="space-y-6">

      {/* WELCOME BANNER */}

      <section className="rounded-2xl p-7
        bg-gradient-to-r from-cyan-950
        to-blue-950 border border-cyan-800
        text-white">

        <p className="text-cyan-400 text-sm mb-3">

          INTELLIGENT ACCESSIBILITY PLATFORM

        </p>

        <h1 className="text-3xl md:text-4xl
          font-bold">

          Welcome to SignBridge AI Pro

        </h1>

        <p className="text-slate-300 mt-4
          max-w-2xl">

          An AI-powered platform for alphabet
          sign recognition, interactive practice
          and accessible communication.

        </p>

        <p className="text-cyan-400 mt-4 text-sm">

          Selected language: {
            language === 'ASL'
              ? 'American Sign Language'
              : 'Indian Sign Language'
          }

        </p>

        <div className="flex flex-wrap gap-3 mt-6">

          <button
            onClick={() =>
              navigate('Live Recognition')
            }
            className="bg-cyan-500 text-slate-950
              font-semibold px-5 py-3 rounded-xl
              flex items-center gap-2"
          >

            <Camera size={20}/>

            Start Recognition

          </button>

          <button
            onClick={() =>
              navigate('Learning Lab')
            }
            className="bg-white/10 px-5 py-3
              rounded-xl flex items-center gap-2"
          >

            <BookOpen size={20}/>

            Start Learning

          </button>

        </div>

      </section>


      {/* LIVE STATISTICS */}

      <div className="grid grid-cols-2
        xl:grid-cols-4 gap-4">

        {cards.map(item => {

          const Icon = item.icon

          return (

            <div
              key={item.title}
              className={`border rounded-2xl
                p-5 ${panel}`}
            >

              <Icon
                size={28}
                className={item.color}
              />

              <p className={`text-sm mt-4 ${muted}`}>

                {item.title}

              </p>

              <h3 className="text-2xl font-bold mt-2">

                {item.value}

              </h3>

            </div>

          )
        })}

      </div>


      {/* FEATURE CARDS */}

      <div>

        <h2 className="text-xl font-semibold mb-4">

          Explore SignBridge

        </h2>

        <div className="grid grid-cols-1
          xl:grid-cols-2 gap-5">

          {features.map(item => {

            const Icon = item.icon

            return (

              <button
                key={item.title}
                onClick={() =>
                  navigate(item.title)
                }
                className={`border rounded-2xl
                  p-6 text-left transition-all
                  hover:border-cyan-500/50 ${panel}`}
              >

                <Icon
                  size={32}
                  className={item.color}
                />

                <h3 className="text-xl
                  font-semibold mt-4">

                  {item.title}

                </h3>

                <p className={`text-sm mt-3 ${muted}`}>

                  {item.description}

                </p>

                <div className="flex items-center
                  gap-2 text-cyan-500 mt-5">

                  Open Module

                  <ArrowRight size={18}/>

                </div>

              </button>

            )
          })}

        </div>

      </div>


      {/* SYSTEM STATUS */}

      <div className="grid grid-cols-1
        xl:grid-cols-2 gap-6">

        <section className={`border rounded-2xl
          p-6 ${panel}`}>

          <div className="flex justify-between
            items-center mb-5">

            <h2 className="text-xl font-semibold
              flex items-center gap-2">

              <Activity className="text-cyan-500"/>

              System Status

            </h2>

            <button
              onClick={() => {

                setLoading(true)

                setRefresh(value => value + 1)
              }}
              aria-label="Refresh system status"
              className="p-2 bg-slate-500/10
                rounded-lg"
            >

              <RefreshCw
                size={18}
                className={
                  loading ? 'animate-spin' : ''
                }
              />

            </button>

          </div>

          {services.map(([name, available]) => (

            <div
              key={name}
              className="flex justify-between
                items-center gap-3 py-4 border-b
                border-slate-500/10"
            >

              <span className="text-sm">

                {name}

              </span>

              <span className={`flex items-center
                gap-2 text-xs ${
                  available
                    ? 'text-emerald-500'
                    : 'text-amber-500'
                }`}>

                {available
                  ? <CheckCircle size={16}/>
                  : <AlertCircle size={16}/>}

                {loading
                  ? 'Checking'
                  : available
                    ? 'Responding'
                    : 'Unavailable'}

              </span>

            </div>

          ))}

          <p className={`text-xs mt-4 ${muted}`}>

            API connectivity does not guarantee
            that every AI model is loaded.

          </p>

        </section>


        {/* USER ACTIVITY */}

        <section className={`border rounded-2xl
          p-6 ${panel}`}>

          <h2 className="text-xl font-semibold mb-5">

            Your Activity

          </h2>

          <div className="grid grid-cols-2 gap-4">

            <div className="bg-cyan-500/10
              rounded-xl p-5">

              <History className="text-cyan-500"/>

              <h3 className="text-3xl
                font-bold mt-3">

                {data ? totalSentences : '--'}

              </h3>

              <p className={`text-sm mt-2 ${muted}`}>

                Recent Saved Sentences

              </p>

            </div>

            <div className="bg-purple-500/10
              rounded-xl p-5">

              <BookOpen className="text-purple-500"/>

              <h3 className="text-3xl
                font-bold mt-3">

                {data ? totalAttempts : '--'}

              </h3>

              <p className={`text-sm mt-2 ${muted}`}>

                Practice Attempts

              </p>

            </div>

          </div>

          <button
            onClick={() => navigate('Analytics')}
            className="w-full mt-5 py-3
              bg-slate-500/10 rounded-xl
              text-cyan-500 font-semibold"
          >

            View Complete Analytics

          </button>

        </section>

      </div>

      {data && !checks.analytics && (

        <p className="text-sm text-amber-500">

          Showing previously loaded analytics.
          Refresh when the backend is available.

        </p>

      )}

      <p className={`text-xs ${muted}`}>

        SignBridge currently recognizes trained
        alphabet signs rather than unrestricted
        sign language conversations.

      </p>

    </div>

  )
}
