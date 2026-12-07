import { useRef, useState } from 'react'
import ChapterContent from './ChapterContent'

export default function ChapterTextEditor({ chapter }) {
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
      <option value="text">Text simplu</option><option value="markdown">Text formatat</option>
    </select></label>
    {format === 'markdown' && <div className="format-toolbar" role="group" aria-label="Formatare text">
      <button type="button" onClick={() => apply('**', '**')}><strong>B</strong> Bold</button>
      <button type="button" onClick={() => apply('*', '*')}><em>I</em> Italic</button>
      <button type="button" onClick={() => apply('## ')}>Titlu</button>
      <button type="button" onClick={() => apply('> ')}>Citat</button>
      <button type="button" onClick={() => apply('- ')}>Listă</button>
    </div>}
    {format === 'markdown' && (chapter?.imagini || []).length > 0 && <div className="format-toolbar" role="group" aria-label="Inserează imagini în text">
      {(chapter.imagini || []).map((image, index) => <button key={image.id} type="button" onClick={() => apply(`\n[imagine:${image.id}]\n`)}>Inserează imaginea {index + 1}</button>)}
    </div>}
    <label>Text<textarea ref={inputRef} name="continut" value={content} onChange={(event) => setContent(event.target.value)} maxLength="200000" rows="10" /></label>
    <details><summary>Previzualizare</summary><ChapterContent content={content} format={format} images={chapter?.imagini || []} /></details>
  </>
}
