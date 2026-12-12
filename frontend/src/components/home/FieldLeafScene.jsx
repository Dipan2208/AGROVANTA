import { useEffect, useRef } from 'react'
import {
  CatmullRomCurve3,
  Group,
  Mesh,
  MeshBasicMaterial,
  PerspectiveCamera,
  Scene,
  TorusGeometry,
  TubeGeometry,
  Vector3,
  WebGLRenderer,
} from 'three'

export default function FieldLeafScene() {
  const canvasRef = useRef(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return undefined

    let renderer
    try {
      renderer = new WebGLRenderer({ canvas, alpha: true, antialias: true })
    } catch (error) {
      console.warn('The decorative 3D leaf could not be initialized.', error)
      return undefined
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5))
    renderer.setClearColor(0x000000, 0)

    const scene = new Scene()
    const camera = new PerspectiveCamera(38, 1, 0.1, 20)
    camera.position.z = 5

    const botanicalGroup = new Group()
    scene.add(botanicalGroup)

    const makeStroke = (points, color, radius) => {
      const curve = new CatmullRomCurve3(points.map(([x, y]) => new Vector3(x, y, 0.04)))
      const geometry = new TubeGeometry(curve, 64, radius, 10, false)
      const material = new MeshBasicMaterial({ color })
      const mesh = new Mesh(geometry, material)
      botanicalGroup.add(mesh)
      return { geometry, material }
    }

    const strokes = [
      makeStroke([
        [-1.04, -1.04], [-0.62, -0.62], [-0.35, -0.05],
        [-0.08, 0.62], [0.18, 1.02], [0.42, 0.65],
        [0.71, -0.08], [1.04, -1.02],
      ], '#173f32', 0.085),
      makeStroke([[-0.48, -0.02], [-0.18, 0.12], [0.18, 0.14], [0.52, 0.04]], '#6e8c70', 0.06),
      makeStroke([[-0.9, -1.16], [-0.42, -1.26], [0.08, -1.24], [0.55, -1.08]], '#bd795a', 0.035),
    ]

    const ringGeometry = new TorusGeometry(1.55, 0.009, 4, 100)
    const ringMaterial = new MeshBasicMaterial({ color: '#6e8c70', transparent: true, opacity: 0.36 })
    const ring = new Mesh(ringGeometry, ringMaterial)
    ring.rotation.x = 0.22
    botanicalGroup.add(ring)

    const resize = () => {
      if (!canvas.parentElement) return
      const { width, height } = canvas.parentElement.getBoundingClientRect()
      if (!width || !height) return
      renderer.setSize(width, height, false)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
    }

    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    let frameId = 0
    const draw = (time = 0) => {
      botanicalGroup.rotation.y = Math.sin(time * 0.00035) * 0.22
      botanicalGroup.rotation.z = Math.sin(time * 0.00022) * 0.035
      renderer.render(scene, camera)
      if (!reducedMotion) frameId = window.requestAnimationFrame(draw)
    }

    resize()
    window.addEventListener('resize', resize)
    draw()

    return () => {
      window.removeEventListener('resize', resize)
      window.cancelAnimationFrame(frameId)
      strokes.forEach(({ geometry, material }) => {
        geometry.dispose()
        material.dispose()
      })
      ringGeometry.dispose()
      ringMaterial.dispose()
      renderer.dispose()
    }
  }, [])

  return <canvas className="hero-botanical-canvas" ref={canvasRef} aria-hidden="true" />
}
