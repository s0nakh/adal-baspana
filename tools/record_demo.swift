// Records the site demo to an MP4 with the system WebKit, no screen capture and no ffmpeg:
//   swift tools/record_demo.swift URL tools/demo_script.js out.mp4 [seconds] [fps]
// The choreography lives in demo_script.js as window.__demo(t): it is called once per frame with the video time in seconds.
import AppKit
import AVFoundation
import WebKit

let a = CommandLine.arguments
guard a.count >= 4 else { print("usage: record_demo.swift URL script.js out.mp4 [seconds] [fps]"); exit(1) }
let seconds = a.count > 4 ? Double(a[4])! : 120, fps = a.count > 5 ? Int32(a[5])! : 10
let width = 1440, height = 900, total = Int(seconds * Double(fps))
let script = try! String(contentsOfFile: a[2], encoding: .utf8)
let outURL = URL(fileURLWithPath: a[3])
try? FileManager.default.removeItem(at: outURL)

let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let config = WKWebViewConfiguration()
let web = WKWebView(frame: NSRect(x: 0, y: 0, width: width, height: height), configuration: config)
let window = NSWindow(contentRect: NSRect(x: -4000, y: 0, width: width, height: height), styleMask: [.borderless], backing: .buffered, defer: false)
window.contentView = web
window.orderFrontRegardless()

let writer = try! AVAssetWriter(outputURL: outURL, fileType: .mp4)
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: width, AVVideoHeightKey: height,
                                                                 AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 6_000_000]])
input.expectsMediaDataInRealTime = false
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB,
                                                                                                         kCVPixelBufferWidthKey as String: width, kCVPixelBufferHeightKey as String: height])
writer.add(input)
writer.startWriting()
writer.startSession(atSourceTime: .zero)

func append(_ image: NSImage, _ index: Int) {
    var buffer: CVPixelBuffer?
    CVPixelBufferPoolCreatePixelBuffer(nil, adaptor.pixelBufferPool!, &buffer)
    guard let pb = buffer else { return }
    CVPixelBufferLockBaseAddress(pb, [])
    let ctx = CGContext(data: CVPixelBufferGetBaseAddress(pb), width: width, height: height, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(pb),
                        space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue)!
    var rect = CGRect(x: 0, y: 0, width: width, height: height)
    if let cg = image.cgImage(forProposedRect: &rect, context: nil, hints: nil) { ctx.draw(cg, in: CGRect(x: 0, y: 0, width: width, height: height)) }
    CVPixelBufferUnlockBaseAddress(pb, [])
    while !input.isReadyForMoreMediaData { usleep(2000) }
    adaptor.append(pb, withPresentationTime: CMTime(value: CMTimeValue(index), timescale: fps))
}

func frame(_ i: Int) {
    if i >= total {
        input.markAsFinished()
        writer.finishWriting { print("saved \(outURL.path) (\(total) frames)"); exit(0) }
        return
    }
    let t = Double(i) / Double(fps)
    // the choreography is injected again after a page change (the demo moves to the specialist page)
    web.evaluateJavaScript("if (!window.__demo && document.readyState !== 'loading') {\n\(script)\n}; window.__demo && window.__demo(\(t)); 0") { _, err in
        if let err = err, i % 50 == 0 { print("js \(i): \(err)") }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) {
            let cfg = WKSnapshotConfiguration()
            cfg.snapshotWidth = NSNumber(value: width)
            web.takeSnapshot(with: cfg) { img, _ in
                if let img = img { append(img, i) }
                if i % 100 == 0 { print("frame \(i)/\(total)") }
                frame(i + 1)
            }
        }
    }
}

web.load(URLRequest(url: URL(string: a[1])!))
DispatchQueue.main.asyncAfter(deadline: .now() + 6) {
    web.evaluateJavaScript(script) { _, err in
        if let err = err { print("script error: \(err)") }
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { frame(0) }
    }
}
app.run()
