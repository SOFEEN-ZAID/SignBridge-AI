
import { useState, useEffect, useCallback } from 'react'

import {
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts'

import {
  BarChart3,
  Database,
  Brain,
  Globe,
  RefreshCw,
  Download,
  Target,
  BookOpen,
  MessageSquare,
  Activity,
  CheckCircle,
  AlertCircle
} from 'lucide-react'


const API = 'http://127.0.0.1:8000/api/analytics'

const COLORS = [
  '#06b6d4',
  '#8b5cf6',
  '#22c55e',
  '#f59e0b',
  '#ec4899',
  '#3b82f6'
]


export default function Analytics({
  dark = true
}) {

  const [data, setData] = useState(null)

  const [language, setLanguage] =
    useState('ALL')

  const [loading, setLoading] =
    useState(true)

  const [error, setError] =
    useState('')

  const [autoRefresh, setAutoRefresh] =
    useState(true)

  const [downloading, setDownloading] =
    useState(false)

  const [refreshVersion, setRefreshVersion] =
    useState(0)

  const panel = dark
    ? 'bg-slate-900 border-slate-800'
    : 'bg-white border-slate-200'

  const muted = dark
    ? 'text-slate-400'
    : 'text-slate-500'

  const axisColor = dark
    ? '#94a3b8'
    : '#64748b'

  const gridColor = dark
    ? '#334155'
    : '#e2e8f0'

  const tooltipStyle = {

    backgroundColor: dark
      ? '#172337'
      : '#ffffff',

    border: `1px solid ${gridColor}`,

    borderRadius: '12px',

    color: dark
      ? '#ffffff'
      : '#0f172a'

  }


  // =====================================
  // LOAD BACKEND ANALYTICS
  // =====================================

  const loadAnalytics = useCallback(
    async (signal) => {

      const response = await fetch(
        `${API}/dashboard`,
        {
          signal,
          cache: 'no-store'
        }
      )

      if (!response.ok) {

        throw new Error(
          'Unable to load analytics.'
        )
      }

      const result = await response.json()

      if (!result.success) {

        throw new Error(
          'Analytics API returned an error.'
        )
      }

      return result

    }, []
  )


  // =====================================
  // AUTOMATIC REFRESH
  // =====================================

  useEffect(() => {

    let cancelled = false

    let timer = null

    let controller = null

    async function refresh() {

      controller = new AbortController()

      const timeout = setTimeout(
        () => controller.abort(),
        20000
      )

      try {

        const result = await loadAnalytics(
          controller.signal
        )

        if (!cancelled) {

          setData(result)

          setError('')
        }

      } catch (err) {

        if (!cancelled) {

          setError(
            err.name === 'AbortError'
              ? 'Analytics request timed out.'
              : err.message
          )
        }

      } finally {

        clearTimeout(timeout)

        if (!cancelled) {

          setLoading(false)

          if (autoRefresh) {

            timer = setTimeout(
              refresh,
              30000
            )
          }
        }
      }
    }

    refresh()

    return () => {

      cancelled = true

      clearTimeout(timer)

      controller?.abort()
    }

  }, [
    loadAnalytics,
    autoRefresh,
    refreshVersion
  ])


  // =====================================
  // DOWNLOAD JSON REPORT
  // =====================================

  async function downloadReport() {

    if (downloading) return

    setDownloading(true)

    try {

      const response = await fetch(
        `${API}/export`,
        {
          signal: AbortSignal.timeout(30000)
        }
      )

      if (!response.ok) {

        throw new Error(
          'Report download failed.'
        )
      }

      const blob = await response.blob()

      const url = URL.createObjectURL(blob)

      const link = document.createElement('a')

      link.href = url

      link.download =
        'signbridge_analytics.json'

      document.body.appendChild(link)

      link.click()

      link.remove()

      setTimeout(
        () => URL.revokeObjectURL(url),
        1000
      )

    } catch (err) {

      setError(err.message)

    } finally {

      setDownloading(false)
    }
  }


  // =====================================
  // PREPARE CHART DATA
  // =====================================

  const selectedLanguages =
    language === 'ALL'
      ? ['ASL', 'ISL']
      : [language]


  const datasets = (
    data?.datasets || []
  ).filter(item =>
    selectedLanguages.includes(
      item.language
    )
  )


  const models = (
    data?.models || []
  ).filter(item =>
    selectedLanguages.includes(
      item.language
    )
  )


  const evaluatedModels = models.filter(
    item =>
      typeof item.accuracy === 'number' &&
      Number.isFinite(item.accuracy)
  )


  const totalImages = datasets.reduce(
    (sum, item) =>
      sum + (item.total_images || 0),
    0
  )


  const totalClasses = datasets.reduce(
    (sum, item) =>
      sum + (item.classes || 0),
    0
  )


  const datasetPie = datasets.map(
    item => ({

      name: item.language,

      value: item.total_images || 0

    })
  )


  const modelChart = evaluatedModels.map(
    item => ({

      name: item.name
        .replace('Random Forest', 'RF'),

      accuracy: item.accuracy

    })
  )


  const alphabetChart = Array.from(
    'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
  ).map(sign => {

    const row = {
      sign
    }

    datasets.forEach(dataset => {

      row[dataset.language] =
        dataset.distribution?.[sign] || 0

    })

    return row

  }).filter(row =>
    selectedLanguages.some(
      lang => row[lang] > 0
    )
  )


  const languageStats =
    selectedLanguages.map(lang => ({

      language: lang,

      ...(data?.[lang] || {})

    }))


  const totalSentences =
    languageStats.reduce(
      (sum, item) =>
        sum + (item.total_sentences || 0),
      0
    )


  const totalSessions =
    languageStats.reduce(
      (sum, item) =>
        sum + (item.total_sessions || 0),
      0
    )


  const totalAttempts =
    languageStats.reduce(
      (sum, item) =>
        sum + (item.learning_attempts || 0),
      0
    )


  const totalCorrect =
    languageStats.reduce(
      (sum, item) =>
        sum + (item.correct_attempts || 0),
      0
    )


  const totalIncorrect =
    totalAttempts - totalCorrect


  const learningAccuracy =
    totalAttempts > 0
      ? (
          totalCorrect /
          totalAttempts * 100
        ).toFixed(2)
      : null


  const learningChart =
    languageStats.map(item => ({

      name: item.language,

      correct: item.correct_attempts || 0,

      incorrect: item.incorrect_attempts || 0

    }))


  const mastery =
    selectedLanguages.flatMap(lang =>

      (data?.[`${lang}_mastery`] || [])
        .map(item => ({

          ...item,

          language: lang,

          label: `${lang} ${item.sign}`

        }))

    )


  const weakSigns = mastery.filter(
    item =>
      item.level === 'Needs practice'
  )


  const strongSigns = mastery.filter(
    item =>
      item.level === 'Strong'
  )


  const masteryChart = mastery.filter(
    item => item.attempts > 0
  )


  // =====================================
  // STATISTIC CARDS
  // =====================================

  const cards = [

    {
      label: 'Dataset Images',
      value: totalImages.toLocaleString(),
      icon: Database,
      color: 'text-cyan-500'
    },

    {
      label: 'Alphabet Classes',
      value: totalClasses,
      icon: BookOpen,
      color: 'text-purple-500'
    },

    {
      label: 'Evaluated Models',
      value: evaluatedModels.length,
      icon: Brain,
      color: 'text-emerald-500'
    },

    {
      label: 'Selected Languages',
      value: selectedLanguages.length,
      icon: Globe,
      color: 'text-amber-500'
    },

    {
      label: 'Recent Saved Sentences',
      value: totalSentences,
      icon: MessageSquare,
      color: 'text-blue-500'
    },

    {
      label: 'Recent Logged Sessions',
      value: totalSessions,
      icon: Activity,
      color: 'text-pink-500'
    },

    {
      label: 'Practice Attempts',
      value: totalAttempts,
      icon: Target,
      color: 'text-orange-500'
    },

    {
      label: 'Practice Accuracy',
      value: learningAccuracy === null
        ? '--'
        : `${learningAccuracy}%`,
      icon: CheckCircle,
      color: 'text-emerald-500'
    }

  ]


  // =====================================
  // LOADING SCREEN
  // =====================================

  if (loading && !data) {

    return (

      <div className="min-h-96 flex
        flex-col items-center justify-center">

        <RefreshCw
          size={40}
          className="animate-spin text-cyan-500"
        />

        <p className={`mt-4 ${muted}`}>

          Loading project analytics...

        </p>

      </div>

    )
  }


  // =====================================
  // CONNECTION ERROR
  // =====================================

  if (!data) {

    return (

      <div className={`border rounded-2xl
        p-8 text-center ${panel}`}>

        <AlertCircle
          size={45}
          className="mx-auto text-red-500"
        />

        <h2 className="text-xl font-bold mt-4">

          Analytics unavailable

        </h2>

        <p className="text-red-500 mt-3">

          {error}

        </p>

        <p className={`mt-3 ${muted}`}>

          Make sure the FastAPI backend
          is running on port 8000.

        </p>

        <button
          onClick={() =>
            setRefreshVersion(v => v + 1)
          }
          className="mt-5 px-5 py-3 rounded-xl
            bg-cyan-500 text-slate-950"
        >

          Retry Connection

        </button>

      </div>

    )
  }


  // =====================================
  // MAIN DASHBOARD
  // =====================================

  return (

    <div className="space-y-6">

      {/* HEADER */}

      <div className="flex flex-wrap
        justify-between items-center gap-4">

        <div>

          <h1 className="text-3xl font-bold
            flex items-center gap-3">

            <BarChart3 className="text-cyan-500"/>

            Advanced Analytics

          </h1>

          <p className={`mt-2 ${muted}`}>

            Model performance, datasets and
            learning insights

          </p>

        </div>

        <div className="flex flex-wrap gap-3">

          <button
            onClick={() =>
              setRefreshVersion(v => v + 1)
            }
            className="flex items-center gap-2
              bg-slate-500/10 rounded-xl px-4 py-3"
          >

            <RefreshCw size={18}/>

            Refresh

          </button>

          <button
            onClick={downloadReport}
            disabled={downloading}
            className="flex items-center gap-2
              bg-cyan-500 text-slate-950
              font-semibold rounded-xl px-4 py-3
              disabled:opacity-50"
          >

            <Download size={18}/>

            {downloading
              ? 'Downloading...'
              : 'Export Full Report'}

          </button>

        </div>

      </div>


      {/* CONNECTION STATUS */}

      <div className={`border rounded-xl
        p-4 ${panel}`}>

        <div className="flex flex-wrap
          justify-between items-center gap-3">

          <div className="flex items-center gap-2">

            <span className={`w-3 h-3
              rounded-full ${
                error
                  ? 'bg-amber-500'
                  : 'bg-emerald-500'
              }`}
            />

            <span className="text-sm">

              {error
                ? 'Showing last available data'
                : 'Backend Connected'}

            </span>

          </div>

          <p className={`text-sm ${muted}`}>

            Last updated: {
              data.generated_at
                ? new Date(
                    data.generated_at
                  ).toLocaleString()
                : '--'
            }

          </p>

          <button
            onClick={() =>
              setAutoRefresh(v => !v)
            }
            className="text-sm
              bg-slate-500/10 px-3 py-2
              rounded-lg"
          >

            Auto Refresh:
            {' '}{autoRefresh ? 'ON' : 'OFF'}

          </button>

        </div>

        {error && (

          <p className="text-amber-500 mt-3">

            {error}

          </p>

        )}

      </div>


      {/* LANGUAGE FILTER */}

      <div className="flex flex-wrap gap-3">

        {[
          ['ALL', 'All Languages'],
          ['ASL', 'American Sign Language'],
          ['ISL', 'Indian Sign Language']
        ].map(([value, label]) => (

          <button
            key={value}
            onClick={() =>
              setLanguage(value)
            }
            className={`rounded-xl px-4 py-3
              text-sm font-medium ${
                language === value
                  ? 'bg-cyan-500 text-slate-950'
                  : 'bg-slate-500/10'
              }`}
          >

            {label}

          </button>

        ))}

      </div>


      {/* STATISTIC CARDS */}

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

              <p className={`text-sm mt-3 ${muted}`}>

                {item.label}

              </p>

              <h2 className="text-3xl
                font-bold mt-2">

                {item.value}

              </h2>

            </div>

          )
        })}

      </div>


      {/* MODEL ACCURACY CHART */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <h2 className="text-xl font-semibold">

          Model Evaluation Performance

        </h2>

        <p className={`text-sm mt-2 mb-5 ${muted}`}>

          Accuracy reported in saved
          model evaluation files.

        </p>

        {modelChart.length > 0 ? (

          <ResponsiveContainer
            width="100%"
            height={320}
          >

            <BarChart
              data={modelChart}
              margin={{
                top: 10,
                right: 10,
                bottom: 45,
                left: 0
              }}
            >

              <CartesianGrid
                strokeDasharray="3 3"
                stroke={gridColor}
              />

              <XAxis
                dataKey="name"
                stroke={axisColor}
                interval={0}
                angle={-20}
                textAnchor="end"
                height={65}
                tick={{ fontSize: 11 }}
              />

              <YAxis
                domain={[0, 100]}
                stroke={axisColor}
                unit="%"
              />

              <Tooltip
                contentStyle={tooltipStyle}
                formatter={value => [
                  `${value}%`,
                  'Evaluation accuracy'
                ]}
              />

              <Bar
                dataKey="accuracy"
                radius={[6, 6, 0, 0]}
                maxBarSize={65}
              >

                {modelChart.map((item, index) => (

                  <Cell
                    key={item.name}
                    fill={
                      COLORS[index % COLORS.length]
                    }
                  />

                ))}

              </Bar>

            </BarChart>

          </ResponsiveContainer>

        ) : (

          <p className={muted}>

            No evaluation reports available.

          </p>

        )}

      </section>


      {/* MODEL PERFORMANCE TABLE */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <h2 className="text-xl font-semibold mb-5">

          Detailed Model Reports

        </h2>

        <div className="overflow-x-auto">

          <table className="w-full text-sm
            text-left whitespace-nowrap">

            <thead className={muted}>

              <tr>

                {[
                  'Model',
                  'Language',
                  'Algorithm',
                  'Accuracy',
                  'Status'
                ].map(item => (

                  <th
                    key={item}
                    className="p-3"
                  >

                    {item}

                  </th>

                ))}

              </tr>

            </thead>

            <tbody>

              {models.map(item => (

                <tr
                  key={item.name}
                  className="border-t
                    border-slate-500/10"
                >

                  <td className="p-3 font-medium">

                    {item.name}

                  </td>

                  <td className="p-3">

                    {item.language}

                  </td>

                  <td className="p-3">

                    {item.algorithm}

                  </td>

                  <td className="p-3
                    font-semibold text-cyan-500">

                    {item.accuracy === null
                      ? '--'
                      : `${item.accuracy}%`}

                  </td>

                  <td className="p-3">

                    <span className={`px-3 py-1
                      rounded-full text-xs ${
                        item.accuracy !== null
                          ? 'bg-emerald-500/10 text-emerald-500'
                          : 'bg-amber-500/10 text-amber-500'
                      }`}>

                      {item.status}

                    </span>

                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

        <p className={`text-xs mt-4 ${muted}`}>

          Evaluation scores come from different
          datasets and test splits. They are not
          guaranteed real-world camera accuracy.

        </p>

      </section>


      {/* DATASET AND PRACTICE CHARTS */}

      <div className="grid grid-cols-1
        lg:grid-cols-2 gap-6">

        <section className={`border rounded-2xl
          p-5 ${panel}`}>

          <h2 className="text-xl font-semibold">

            Dataset Distribution

          </h2>

          {totalImages > 0 ? (

            <ResponsiveContainer
              width="100%"
              height={300}
            >

              <PieChart>

                <Pie
                  data={datasetPie}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={65}
                  outerRadius={100}
                  paddingAngle={3}
                  label={({ name, percent }) =>
                    `${name} ${(percent * 100).toFixed(0)}%`
                  }
                >

                  {datasetPie.map(item => (

                    <Cell
                      key={item.name}
                      fill={
                        item.name === 'ASL'
                          ? '#06b6d4'
                          : '#8b5cf6'
                      }
                    />

                  ))}

                </Pie>

                <Tooltip
                  contentStyle={tooltipStyle}
                />

                <Legend/>

              </PieChart>

            </ResponsiveContainer>

          ) : (

            <p className={`mt-5 ${muted}`}>

              No processed dataset images found.

            </p>

          )}

          {datasets.map(item => (

            <div
              key={item.language}
              className="flex justify-between
                border-t border-slate-500/10
                py-3 text-sm"
            >

              <span>{item.language}</span>

              <span>

                {item.available
                  ? `${item.total_images.toLocaleString()} images`
                  : 'Dataset unavailable'}

              </span>

            </div>

          ))}

        </section>


        <section className={`border rounded-2xl
          p-5 ${panel}`}>

          <h2 className="text-xl font-semibold">

            Learning Performance

          </h2>

          {totalAttempts > 0 ? (

            <ResponsiveContainer
              width="100%"
              height={300}
            >

              <BarChart data={learningChart}>

                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke={gridColor}
                />

                <XAxis
                  dataKey="name"
                  stroke={axisColor}
                />

                <YAxis
                  allowDecimals={false}
                  stroke={axisColor}
                />

                <Tooltip
                  contentStyle={tooltipStyle}
                />

                <Legend/>

                <Bar
                  dataKey="correct"
                  name="Correct"
                  fill="#22c55e"
                  radius={[5, 5, 0, 0]}
                />

                <Bar
                  dataKey="incorrect"
                  name="Incorrect"
                  fill="#f59e0b"
                  radius={[5, 5, 0, 0]}
                />

              </BarChart>

            </ResponsiveContainer>

          ) : (

            <div className="h-72 flex
              items-center justify-center">

              <p className={muted}>

                Complete Learning Lab practice
                to generate statistics.

              </p>

            </div>

          )}

          <div className="grid grid-cols-2 gap-3">

            <div className="bg-emerald-500/10
              rounded-xl p-4">

              <p className="text-sm">

                Correct

              </p>

              <h3 className="text-2xl font-bold
                text-emerald-500">

                {totalCorrect}

              </h3>

            </div>

            <div className="bg-amber-500/10
              rounded-xl p-4">

              <p className="text-sm">

                Incorrect

              </p>

              <h3 className="text-2xl font-bold
                text-amber-500">

                {totalIncorrect}

              </h3>

            </div>

          </div>

        </section>

      </div>


      {/* ALPHABET DATASET DISTRIBUTION */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <h2 className="text-xl font-semibold mb-5">

          Alphabet-wise Dataset Distribution

        </h2>

        {alphabetChart.length > 0 ? (

          <ResponsiveContainer
            width="100%"
            height={320}
          >

            <BarChart data={alphabetChart}>

              <CartesianGrid
                strokeDasharray="3 3"
                stroke={gridColor}
              />

              <XAxis
                dataKey="sign"
                stroke={axisColor}
                interval={0}
                tick={{ fontSize: 10 }}
              />

              <YAxis
                stroke={axisColor}
                allowDecimals={false}
              />

              <Tooltip
                contentStyle={tooltipStyle}
              />

              <Legend/>

              {selectedLanguages.includes('ASL') && (

                <Bar
                  dataKey="ASL"
                  fill="#06b6d4"
                  radius={[3, 3, 0, 0]}
                />

              )}

              {selectedLanguages.includes('ISL') && (

                <Bar
                  dataKey="ISL"
                  fill="#8b5cf6"
                  radius={[3, 3, 0, 0]}
                />

              )}

            </BarChart>

          </ResponsiveContainer>

        ) : (

          <p className={muted}>

            Dataset distribution unavailable.

          </p>

        )}

      </section>


      {/* ALPHABET PRACTICE ACCURACY */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <h2 className="text-xl font-semibold mb-5">

          Alphabet Practice Accuracy

        </h2>

        {masteryChart.length > 0 ? (

          <ResponsiveContainer
            width="100%"
            height={330}
          >

            <BarChart
              data={masteryChart}
              margin={{
                bottom: 35
              }}
            >

              <CartesianGrid
                strokeDasharray="3 3"
                stroke={gridColor}
              />

              <XAxis
                dataKey="label"
                stroke={axisColor}
                angle={-35}
                textAnchor="end"
                height={65}
                tick={{ fontSize: 10 }}
              />

              <YAxis
                domain={[0, 100]}
                unit="%"
                stroke={axisColor}
              />

              <Tooltip
                contentStyle={tooltipStyle}
                formatter={value => [
                  `${value}%`,
                  'Practice accuracy'
                ]}
              />

              <Bar
                dataKey="accuracy"
                radius={[5, 5, 0, 0]}
              >

                {masteryChart.map(item => (

                  <Cell
                    key={item.label}
                    fill={
                      item.level === 'Strong'
                        ? '#22c55e'
                        : item.level === 'Needs practice'
                          ? '#f59e0b'
                          : '#06b6d4'
                    }
                  />

                ))}

              </Bar>

            </BarChart>

          </ResponsiveContainer>

        ) : (

          <p className={muted}>

            No alphabet practice results yet.

          </p>

        )}

      </section>


      {/* WEAK AND STRONG LETTERS */}

      <div className="grid grid-cols-1
        lg:grid-cols-2 gap-6">

        <section className={`border rounded-2xl
          p-5 ${panel}`}>

          <h2 className="text-xl font-semibold
            text-amber-500 mb-4">

            Letters Needing Practice

          </h2>

          {weakSigns.length ? (

            <div className="space-y-3">

              {weakSigns.map(item => (

                <div
                  key={item.label}
                  className="flex items-center
                    justify-between bg-amber-500/5
                    rounded-xl p-4"
                >

                  <div>

                    <p className="font-bold">

                      {item.label}

                    </p>

                    <p className={`text-xs ${muted}`}>

                      {item.attempts} attempts

                    </p>

                  </div>

                  <span className="text-amber-500
                    font-semibold">

                    {item.accuracy}%

                  </span>

                </div>

              ))}

            </div>

          ) : (

            <p className={muted}>

              No letters currently classified
              as needing practice.

            </p>

          )}

        </section>


        <section className={`border rounded-2xl
          p-5 ${panel}`}>

          <h2 className="text-xl font-semibold
            text-emerald-500 mb-4">

            Strong Letters

          </h2>

          {strongSigns.length ? (

            <div className="space-y-3">

              {strongSigns.map(item => (

                <div
                  key={item.label}
                  className="flex items-center
                    justify-between bg-emerald-500/5
                    rounded-xl p-4"
                >

                  <div>

                    <p className="font-bold">

                      {item.label}

                    </p>

                    <p className={`text-xs ${muted}`}>

                      {item.attempts} attempts

                    </p>

                  </div>

                  <span className="text-emerald-500
                    font-semibold">

                    {item.accuracy}%

                  </span>

                </div>

              ))}

            </div>

          ) : (

            <p className={muted}>

              More practice is needed to
              classify strong letters.

            </p>

          )}

        </section>

      </div>


      {/* LANGUAGE STATISTICS */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <h2 className="text-xl font-semibold mb-5">

          Language Statistics

        </h2>

        <div className="grid grid-cols-1
          lg:grid-cols-2 gap-4">

          {languageStats.map(item => (

            <div
              key={item.language}
              className="bg-slate-500/5
                rounded-xl p-5"
            >

              <h3 className="text-xl
                font-bold text-cyan-500 mb-4">

                {item.language}

              </h3>

              {[
                [
                  'Saved Sentences',
                  item.total_sentences || 0
                ],
                [
                  'Logged Sessions',
                  item.total_sessions || 0
                ],
                [
                  'Logged Recognized Signs',
                  item.recognized_signs || 0
                ],
                [
                  'Logged Duration',
                  `${item.total_duration_seconds || 0}s`
                ],
                [
                  'Average Confidence',
                  item.recognized_signs
                    ? `${item.average_confidence}%`
                    : '--'
                ],
                [
                  'Practice Attempts',
                  item.learning_attempts || 0
                ],
                [
                  'Practice Accuracy',
                  item.learning_attempts
                    ? `${item.learning_accuracy}%`
                    : '--'
                ]
              ].map(([label, value]) => (

                <div
                  key={label}
                  className="flex justify-between
                    gap-3 py-3 border-b
                    border-slate-500/10 text-sm"
                >

                  <span className={muted}>

                    {label}

                  </span>

                  <span className="font-semibold">

                    {value}

                  </span>

                </div>

              ))}

            </div>

          ))}

        </div>

      </section>


      {/* FOOTER */}

      <div className={`text-xs space-y-2 ${muted}`}>

        <p>

          Recognition history statistics use
          up to 1,000 recent records from
          the existing analytics engine.

        </p>

        <p>

          Practice accuracy measures agreement
          with the recognition model, not formal
          sign language proficiency.

        </p>

        <p>

          SignBridge AI Pro | Advanced Analytics

        </p>

      </div>

    </div>

  )
}
