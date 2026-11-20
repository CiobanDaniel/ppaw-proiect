import './App.css'
import CategoryManager from './components/CategoryManager'
import PublicCatalog from './components/PublicCatalog'

function App() { return window.location.pathname === '/admin/categorii-api' ? <CategoryManager /> : <PublicCatalog /> }

export default App
