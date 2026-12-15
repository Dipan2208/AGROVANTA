import { useEffect, useRef } from 'react'
import {
  Group,
  Mesh,
  MeshBasicMaterial,
  PerspectiveCamera,
  Scene,
  TorusGeometry,
  WebGLRenderer,
} from 'three'

export default function FieldOrbitScene() {
  const canvasRef = useRef(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return undefined

    let renderer
    try {
      renderer = new WebGLRenderer({ canvas, alpha: true, antialias: true })
    } catch (error) {
      console.warn('The decorative 3D field rings could not be initialized.', error)
      return undefined
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5))
    renderer.setClearColor(0x000000, 0)

    const scene = new Scene()
    const camera = new PerspectiveCamera(38, 1, 0.1, 20)
    camera.position.z = 5

    const orbitGroup = new Group()
    scene.add(orbitGroup)

    const orbitGeometry = new TorusGeometry(1.42, 0.012, 6, 120)
    const orbitMaterial = new MeshBasicMaterial({ color: '#173f32', transparent: true, opacity: 0.34 })
    const orbit = new Mesh(orbitGeometry, orbitMaterial)
    orbitGroup.add(orbit)

    const innerGeometry = new TorusGeometry(1.12, 0.009, 6, 120)
    const innerMaterial = new MeshBasicMaterial({ color: '#bd795a', transparent: true, opacity: 0.46 })
    const innerOrbit = new Mesh(innerGeometry, innerMaterial)
    orbitGroup.add(innerOrbit)

    const resize = () => {
      if (!canvas.parentElement) return
      const { width, height } = canvas.parentElement.getBoundingClientRect()
      if (!width || !height) return
      renderer.setSize(width, height, false)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
    }

    const draw = () => {
      renderer.render(scene, camera)
    }

    resize()
    window.addEventListener('resize', resize)
    draw()

    return () => {
      window.removeEventListener('resize', resize)
      orbitGeometry.dispose()
      orbitMaterial.dispose()
      innerGeometry.dispose()
      innerMaterial.dispose()
      renderer.dispose()
    }
  }, [])

  return <canvas className="hero-botanical-canvas" ref={canvasRef} aria-hidden="true" />
}
