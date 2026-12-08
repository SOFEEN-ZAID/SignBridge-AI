
import { useState, useEffect } from 'react'

import {
  History as HistoryIcon,
  Search,
  RefreshCw,
  Download,
  Volume2,
  Copy,
  Trash2,
  MessageSquare,
  Globe,
  Database
} from 'lucide-react'

const API = 'http://127.0.0.1:8000/api/history'

export default function History({ dark = true }) {

  const [records, setRecords] = useState([])
  const [language, setLanguage] = useState('ALL')
  const [search, setSearch] = useState('')

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [deleting, setDeleting] = useState(null)

  const [refreshVersion, setRefreshVersion] =
    useState(0)

  const panel = dark
    ? 'bg-slate-900 border-slate-800'
    : 'bg-white border-slate-200'

  const muted = dark
    ? 'text-slate-400'
    : 'text-slate-500'

  const buttonStyle =
    'bg-slate-500/10 rounded-xl px-4 py-3 flex items-center gap-2'

  // Load saved sentences from SQLite

  useEffect(() => {

    const controller = new AbortController()

    async function loadHistory() {

      setLoading(true)
      setError('')

      try {

        const response = await fetch(
          `${API}/sentences?limit=1000`,
          {
            signal: controller.signal
          }
        )

        if (!response.ok) {

          throw new Error(
            'Unable to load recognition history.'
          )
        }

        const result = await response.json()

        if (!controller.signal.aborted) {

          setRecords(result.sentences || [])
        }

      } catch (err) {

        if (!controller.signal.aborted) {

          setError(
            err.message +
            ' Make sure FastAPI is running.'
          )
        }

      } finally {

        if (!controller.signal.aborted) {

          setLoading(false)
        }
      }
    }

    loadHistory()

    return () => controller.abort()

  }, [refreshVersion])

  // Filter records

  const filteredRecords = records.filter(item => {

    const matchesLanguage =
      language === 'ALL' ||
      item.language === language

    const matchesSearch =
      (item.sentence || '')
        .toLowerCase()
        .includes(search.trim().toLowerCase())

    return matchesLanguage && matchesSearch
  })

  const aslCount = records.filter(
    item => item.language === 'ASL'
  ).length

  const islCount = records.filter(
    item => item.language === 'ISL'
  ).length

  // Speak saved sentence

  function speakSentence(sentence) {

    if (!sentence) return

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

    setMessage('Speaking sentence...')
  }

  // Copy saved sentence

  async function copySentence(sentence) {

    try {

      await navigator.clipboard.writeText(sentence)

      setMessage('Sentence copied successfully.')

    } catch {

      setMessage('Unable to copy sentence.')
    }
  }

  // Delete saved sentence

  async function deleteSentence(id) {

    if (deleting !== null) return

    const confirmed = window.confirm(
      'Are you sure you want to delete this sentence?'
    )

    if (!confirmed) return

    setDeleting(id)
    setMessage('')
    setError('')

    try {

      const response = await fetch(
        `${API}/sentences/${id}`,
        {
          method: 'DELETE',
          signal: AbortSignal.timeout(10000)
        }
      )

      const result = await response.json()

      if (!response.ok || !result.success) {

        throw new Error(
          'Unable to delete sentence.'
        )
      }

      setRecords(previous =>
        previous.filter(item => item.id !== id)
      )

      setMessage('Delete request completed.')

      setRefreshVersion(value => value + 1)

    } catch (err) {

      setError(err.message)

    } finally {

      setDeleting(null)
    }
  }

  // Export filtered history

  async function exportHistory() {

    try {

      const params = new URLSearchParams({
        language,
        search
      })

      const response = await fetch(
        `${API}/export?${params.toString()}`,
        {
          signal: AbortSignal.timeout(10000)
        }
      )

      if (!response.ok) {

        throw new Error('CSV export failed.')
      }

      const blob = await response.blob()

      const url = URL.createObjectURL(blob)

      const link = document.createElement('a')

      link.href = url
      link.download = 'signbridge_history.csv'

      document.body.appendChild(link)

      link.click()
      link.remove()

      setTimeout(
        () => URL.revokeObjectURL(url),
        1000
      )

      setMessage('CSV download requested.')

    } catch (err) {

      setError(err.message)
    }
  }

  const stats = [

    {
      label: 'Recent Sentences',
      value: records.length,
      icon: MessageSquare,
      color: 'text-cyan-500'
    },

    {
      label: 'ASL Sentences',
      value: aslCount,
      icon: Globe,
      color: 'text-emerald-500'
    },

    {
      label: 'ISL Sentences',
      value: islCount,
      icon: Globe,
      color: 'text-purple-500'
    },

    {
      label: 'Filtered Results',
      value: filteredRecords.length,
      icon: Database,
      color: 'text-amber-500'
    }
  ]

  return (

    <div className="space-y-6">

      {/* Page heading */}

      <div className="flex flex-wrap
        justify-between items-center gap-4">

        <div>

          <h1 className="text-3xl font-bold
            flex items-center gap-3">

            <HistoryIcon className="text-cyan-500"/>

            Recognition History

          </h1>

          <p className={`mt-2 ${muted}`}>

            Manage your saved sign language sentences

          </p>

        </div>

        <div className="flex flex-wrap gap-3">

          <button
            onClick={() =>
              setRefreshVersion(value => value + 1)
            }
            disabled={loading}
            className={`${buttonStyle}
              disabled:opacity-40`}
          >

            <RefreshCw
              size={18}
              className={loading ? 'animate-spin' : ''}
            />

            Refresh

          </button>

          <button
            onClick={exportHistory}
            disabled={loading || !!error}
            className="bg-emerald-500 text-white
              rounded-xl px-4 py-3 font-semibold
              flex items-center gap-2
              disabled:opacity-40"
          >

            <Download size={18}/>

            Export CSV

          </button>

        </div>

      </div>

      {/* Statistics cards */}

      <div className="grid grid-cols-1
        sm:grid-cols-2 xl:grid-cols-4 gap-4">

        {stats.map(item => {

          const Icon = item.icon

          return (

            <div
              key={item.label}
              className={`border rounded-2xl
                p-5 ${panel}`}
            >

              <Icon className={item.color}/>

              <p className={`mt-4 text-sm ${muted}`}>

                {item.label}

              </p>

              <h2 className="text-3xl font-bold mt-2">

                {loading ? '--' : item.value}

              </h2>

            </div>

          )
        })}

      </div>

      {/* Search and language filters */}

      <section className={`border rounded-2xl
        p-5 ${panel}`}>

        <div className="grid grid-cols-1
          md:grid-cols-3 gap-4">

          <div className="md:col-span-2 relative">

            <Search
              size={20}
              className={`absolute left-4 top-4 ${muted}`}
            />

            <input
              type="text"
              value={search}
              maxLength={500}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search saved sentences..."
              className="w-full bg-slate-500/5
                border border-slate-500/20
                rounded-xl py-4 pl-12 pr-4
                outline-none focus:border-cyan-500"
            />

          </div>

          <select
            value={language}
            onChange={e => setLanguage(e.target.value)}
            className={`border rounded-xl
              px-4 py-4 ${panel}`}
          >

            <option value="ALL">
              All Languages
            </option>

            <option value="ASL">
              American Sign Language
            </option>

            <option value="ISL">
              Indian Sign Language
            </option>

          </select>

        </div>

      </section>

      {/* Messages */}

      {error && (

        <div className="bg-red-500/10 text-red-500
          rounded-xl p-4">

          {error}

        </div>

      )}

      {message && (

        <div className="bg-cyan-500/10 text-cyan-500
          rounded-xl p-4">

          {message}

        </div>

      )}

      {/* History table */}

      <section className={`border rounded-2xl
        overflow-hidden ${panel}`}>

        <div className="p-5 border-b
          border-slate-500/10">

          <h2 className="font-semibold text-lg">

            Saved Sentences

          </h2>

          <p className={`text-sm mt-1 ${muted}`}>

            Showing {filteredRecords.length} records
            from the latest 1,000 saved sentences

          </p>

        </div>

        {loading ? (

          <div className="p-16 text-center">

            <RefreshCw
              className="animate-spin mx-auto
                text-cyan-500"
              size={36}
            />

            <p className={`mt-4 ${muted}`}>

              Loading recognition history...

            </p>

          </div>

        ) : error && records.length === 0 ? (

          <div className="p-12 text-center">

            Unable to load history.

          </div>

        ) : filteredRecords.length === 0 ? (

          <div className="p-16 text-center">

            <HistoryIcon
              size={60}
              className="mx-auto text-slate-500"
            />

            <h3 className="text-xl font-semibold mt-4">

              No matching sentences

            </h3>

            <p className={`mt-2 ${muted}`}>

              Save a sentence from Live Recognition
              or change your search filters.

            </p>

          </div>

        ) : (

          <div className="overflow-x-auto">

            <table className="w-full text-left">

              <thead className="bg-slate-500/5">

                <tr className={`text-sm ${muted}`}>

                  <th className="p-4">ID</th>
                  <th className="p-4">Sentence</th>
                  <th className="p-4">Language</th>
                  <th className="p-4">Characters</th>
                  <th className="p-4">Words</th>
                  <th className="p-4">Date</th>
                  <th className="p-4">Actions</th>

                </tr>

              </thead>

              <tbody>

                {filteredRecords.map(item => (

                  <tr
                    key={item.id}
                    className="border-t
                      border-slate-500/10
                      hover:bg-slate-500/5"
                  >

                    <td className={`p-4 ${muted}`}>

                      #{item.id}

                    </td>

                    <td className="p-4 font-medium
                      min-w-48 max-w-sm break-words">

                      {item.sentence}

                    </td>

                    <td className="p-4">

                      <span className={`px-3 py-1
                        rounded-full text-xs font-semibold ${
                          item.language === 'ASL'
                            ? 'bg-cyan-500/10 text-cyan-500'
                            : 'bg-purple-500/10 text-purple-500'
                        }`}>

                        {item.language}

                      </span>

                    </td>

                    <td className="p-4">

                      {item.characters ??
                        item.sentence.length}

                    </td>

                    <td className="p-4">

                      {item.words ??
                        item.sentence.trim()
                          .split(/\s+/).length}

                    </td>

                    <td className={`p-4 text-sm
                      whitespace-nowrap ${muted}`}>

                      {item.created_at || '--'}

                    </td>

                    <td className="p-4">

                      <div className="flex gap-2">

                        <button
                          title="Speak sentence"
                          aria-label="Speak sentence"
                          onClick={() =>
                            speakSentence(item.sentence)
                          }
                          className="p-2 rounded-lg
                            bg-cyan-500/10 text-cyan-500"
                        >

                          <Volume2 size={18}/>

                        </button>

                        <button
                          title="Copy sentence"
                          aria-label="Copy sentence"
                          onClick={() =>
                            copySentence(item.sentence)
                          }
                          className="p-2 rounded-lg
                            bg-slate-500/10"
                        >

                          <Copy size={18}/>

                        </button>

                        <button
                          title="Delete sentence"
                          aria-label="Delete sentence"
                          disabled={deleting !== null}
                          onClick={() =>
                            deleteSentence(item.id)
                          }
                          className="p-2 rounded-lg
                            bg-red-500/10 text-red-500
                            disabled:opacity-40"
                        >

                          {deleting === item.id
                            ? <RefreshCw
                                size={18}
                                className="animate-spin"
                              />
                            : <Trash2 size={18}/>
                          }

                        </button>

                      </div>

                    </td>

                  </tr>

                ))}

              </tbody>

            </table>

          </div>

        )}

      </section>

      <p className={`text-sm ${muted}`}>

        Recognition history is stored locally
        in the SignBridge SQLite database.

      </p>

    </div>
  )
}
