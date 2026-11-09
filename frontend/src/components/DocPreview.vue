<template>
  <el-dialog
    v-model="visible"
    :title="title"
    width="72%"
    top="4vh"
    destroy-on-close
    @closed="onClosed"
  >
    <div class="preview-body" v-loading="pdfLoading">
      <div v-if="isImage" class="preview-img-wrap">
        <img :src="url" alt="文件预览" />
      </div>
      <template v-else>
        <p v-if="!pdfLoading && !pages.length" class="preview-error">该文件无法在线预览，请下载查看</p>
        <div v-for="(n, i) in pages" :key="i" class="pdf-page">
          <canvas :ref="(el) => setCanvasRef(i, el)" />
        </div>
      </template>
    </div>
  </el-dialog>
</template>

<script setup>
import { nextTick, ref } from 'vue'
import { ElMessage } from 'element-plus'
import * as pdfjsLib from 'pdfjs-dist'
import workerUrl from 'pdfjs-dist/build/pdf.worker.min.js?url'

pdfjsLib.GlobalWorkerOptions.workerSrc = workerUrl

const IMAGE_EXTS = ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp']

const visible = ref(false)
const title = ref('')
const url = ref('')
const isImage = ref(false)
const pdfLoading = ref(false)
const pages = ref([])
const canvasRefs = ref({})
let pdfDoc = null

const setCanvasRef = (i, el) => {
  canvasRefs.value[i] = el
}

const renderPdf = async (u) => {
  pdfLoading.value = true
  try {
    const res = await fetch(u)
    if (!res.ok) throw new Error('加载失败')
    const data = await res.arrayBuffer()
    const pdf = await pdfjsLib.getDocument({ data }).promise
    pdfDoc = pdf
    pages.value = Array.from({ length: pdf.numPages }, (_, i) => i + 1)
    await nextTick()
    for (let i = 0; i < pdf.numPages; i++) {
      const canvas = canvasRefs.value[i]
      if (!canvas) continue
      const page = await pdf.getPage(i + 1)
      const vp = page.getViewport({ scale: 1.4 })
      canvas.width = vp.width
      canvas.height = vp.height
      await page.render({ canvasContext: canvas.getContext('2d'), viewport: vp }).promise
    }
  } catch (e) {
    console.error('PDF 预览失败', e)
    pages.value = []
    ElMessage.error('该文件无法在线预览，请下载查看')
  } finally {
    pdfLoading.value = false
  }
}

const open = async ({ url: u, title: t, fileName }) => {
  const ext = (fileName || '').split('.').pop().toLowerCase()
  title.value = t || ''
  url.value = ''
  isImage.value = IMAGE_EXTS.includes(ext)
  pages.value = []
  canvasRefs.value = {}
  pdfDoc?.destroy?.()
  pdfDoc = null
  visible.value = true
  if (isImage.value) {
    url.value = u
  } else {
    await renderPdf(u)
  }
}

const onClosed = () => {
  pdfDoc?.destroy?.()
  pdfDoc = null
  pages.value = []
  canvasRefs.value = {}
}

defineExpose({ open })
</script>

<style scoped>
.preview-body {
  min-height: 200px;
  max-height: 76vh;
  overflow: auto;
  background: #f5f6f8;
  padding: 16px;
  border-radius: 6px;
}
.preview-img-wrap {
  text-align: center;
}
.preview-img-wrap img {
  max-width: 100%;
  max-height: 72vh;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.15);
  border-radius: 4px;
}
.pdf-page {
  width: fit-content;
  margin: 0 auto 14px;
  padding: 8px;
  background: #fff;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.15);
  border-radius: 4px;
}
.pdf-page canvas {
  display: block;
  max-width: 100%;
  height: auto;
}
.preview-error {
  text-align: center;
  color: #8a94a6;
  padding: 40px 0;
}
</style>
