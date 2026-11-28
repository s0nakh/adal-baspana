// Real-browser check with the system WebKit (the engine of Safari): swift tools/webshot.swift URL out.png [wait_seconds] [width] [height] [js-before-shot]
// Prints console output and page errors, then the page text length, and saves a PNG snapshot.
import AppKit
import WebKit

final class Shot: NSObject, WKScriptMessageHandler, WKNavigationDelegate {
    let web: WKWebView
    let window: NSWindow
    init(width: CGFloat, height: CGFloat) {
        let config = WKWebViewConfiguration()
        let controller = WKUserContentController()
        let hook = """
        (function(){const send=(k,a)=>{try{window.webkit.messageHandlers.log.postMessage(k+': '+a.map(x=>typeof x==='string'?x:JSON.stringify(x)).join(' '))}catch(e){}};
        ['log','warn','error'].forEach(k=>{const o=console[k];console[k]=function(){send(k,[...arguments]);o.apply(console,arguments)}});
        addEventListener('error',e=>send('pageerror',[e.message,e.filename+':'+e.lineno]));
        addEventListener('unhandledrejection',e=>send('rejection',[String(e.reason&&e.reason.message||e.reason)]));})();
        """
        controller.addUserScript(WKUserScript(source: hook, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        config.userContentController = controller
        web = WKWebView(frame: NSRect(x: 0, y: 0, width: width, height: height), configuration: config)
        window = NSWindow(contentRect: NSRect(x: -3000, y: 0, width: width, height: height), styleMask: [.borderless], backing: .buffered, defer: false)
        super.init()
        controller.add(self, name: "log")
        web.navigationDelegate = self
        window.contentView = web
        window.orderFrontRegardless()
    }
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) { print("[web] \(m.body)") }
}

let a = CommandLine.arguments
guard a.count >= 3 else { print("usage: webshot.swift URL out.png [wait] [w] [h] [js]"); exit(1) }
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let shot = Shot(width: a.count > 4 ? CGFloat(Double(a[4])!) : 1440, height: a.count > 5 ? CGFloat(Double(a[5])!) : 900)
shot.web.load(URLRequest(url: URL(string: a[1])!))
let wait = a.count > 3 ? Double(a[3])! : 12
let js = a.count > 6 ? a[6] : ""
DispatchQueue.main.asyncAfter(deadline: .now() + wait) {
    func finish() {
        shot.web.evaluateJavaScript("document.body ? document.body.innerText.length + ' chars; boot=' + ((document.getElementById('adal-boot')||{}).textContent||'-') : 'no body'") { r, _ in
            print("[page] \(r ?? "?")")
            shot.web.takeSnapshot(with: nil) { img, _ in
                if let img = img, let tiff = img.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff), let png = rep.representation(using: .png, properties: [:]) {
                    try? png.write(to: URL(fileURLWithPath: a[2])); print("saved \(a[2])")
                }
                exit(0)
            }
        }
    }
    if js.isEmpty { finish() } else { shot.web.evaluateJavaScript(js) { _, e in if let e = e { print("[js error] \(e)") }; DispatchQueue.main.asyncAfter(deadline: .now() + (Double(ProcessInfo.processInfo.environment["AFTER"] ?? "3") ?? 3)) { finish() } } }
}
app.run()
