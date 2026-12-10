# 备忘录原尺寸截图

每套的全部备忘录在最终排版确认后截图，再打包。常规画布是 1080 × 1440，按定稿实际尺寸核对。主封面、无字备选和发布文案直接使用确认稿。

1. 在本地临时目录保存定稿图片，记录套号、页码和原文件名。准备一个白底预览页，每次显示一张，设 `html`、`body` 和图片外边距为零，图片从页面左上角开始按原尺寸显示。使用本地文件和 Ego 浏览器的工作空间。
2. 先试一张。将浏览器视口尺寸设为图像原始宽高，设备像素比设为 1。图片解码后检查 `naturalWidth`、`naturalHeight` 和显示位置。从 `(0, 0)` 截取与原图同宽同高的 PNG。每次新开截图脚本或浏览器页面时重新确认视口和像素比，避免系统显示缩放裁掉最后几行。
3. 样张通过后复用页面，按原顺序加载和截图。逐张比对输出尺寸和原图像素；全量像素比对可用 Pillow 的 `ImageChops.difference` 比较 RGB 画面。比对有差异的页，先查页底裁切、缩放或加载状态，修正后重截。
4. 用通过核验的截图按原文件名替换备忘录内页，检查每个日包的截图数量、页码和发布顺序。保留定稿源图以便改稿，交付包使用截图版，完成后按 Ego 的工作空间指引收尾。

在 Ego 的自建预览页中，可用以下设置。先按当前 Ego 技能确认接口，再把 `outputPath` 换成实际绝对路径。

```js
const width = 1080;
const height = 1440;
await page.cdp("Emulation.setDeviceMetricsOverride", {
  width,
  height,
  deviceScaleFactor: 1,
  mobile: false,
});
// 等待当前图片完成解码和渲染，核对尺寸后截图。
await page.screenshot({
  path: outputPath,
  clip: { x: 0, y: 0, width, height },
  scale: "css",
});
```
