import { useRef, useState } from 'react'
import ChapterContent from '../reader/ChapterContent'
import { useText } from '../languageContext'

export default function ChapterTextEditor({ chapter }) {
  const text = useText()
  const [content, setContent] = useState(chapter?.continut || '')
  const [format, setFormat] = useState(chapter?.format_continut || 'markdown')
  const inputRef = useRef(null)

  function apply(before, after = '') {
    const input = inputRef.current
    const start = input.selectionStart
    const end = input.selectionEnd
    const next = content.slice(0, start) + before + content.slice(start, end) + after + content.slice(end)
    if (next.length > 200000) return
    setContent(next)
    requestAnimationFrame(() => { input.focus(); input.setSelectionRange(start + before.length, end + before.length) })
  }

  return <>
    <label>Format<select name="format_continut" value={format} onChange={(event) => setFormat(event.target.value)}>
      <option value="text">{text('Text simplu', 'Plain text')}</option><option value="markdown">{text('Text formatat', 'Formatted text')}</option>
    </select></label>
    {format === 'markdown' && <div className="format-toolbar" role="group" aria-label={text('Formatare text', 'Text formatting')}>
      <button type="button" onClick={() => apply('**', '**')}><strong>B</strong> Bold</button>
      <button type="button" onClick={() => apply('*', '*')}><em>I</em> Italic</button>
      <button type="button" onClick={() => apply('## ')}>{text('Titlu', 'Heading')}</button>
      <button type="button" onClick={() => apply('> ')}>{text('Citat', 'Quote')}</button>
      <button type="button" onClick={() => apply('- ')}>{text('Listă', 'List')}</button>
    </div>}
    {format === 'markdown' && (chapter?.imagini || []).length > 0 && <div className="format-toolbar" role="group" aria-label={text('Inserează imagini în text', 'Insert images into text')}>
      {(chapter.imagini || []).map((image, index) => <button key={image.id} type="button" onClick={() => apply(`\n[imagine:${image.id}]\n`)}>{text('Inserează imaginea', 'Insert image')} {index + 1}</button>)}
    </div>}
    <label>Text<textarea ref={inputRef} name="continut" value={content} onChange={(event) => setContent(event.target.value)} maxLength="200000" rows="10" /></label>
    <details><summary>{text('Previzualizare', 'Preview')}</summary><ChapterContent content={content} format={format} images={chapter?.imagini || []} /></details>
  </>
}
