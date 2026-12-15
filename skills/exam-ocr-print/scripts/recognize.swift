import Foundation
import Vision
// Keep reading order, confidence, alternative readings and normalized bottom-left boxes.
let env = ProcessInfo.processInfo.environment
let tag = env["OCR_TAG"] ?? "ocr"
let languages = (env["OCR_LANGS"] ?? "en-US,zh-Hans").components(separatedBy: ",")
var failed = false
for name in CommandLine.arguments.dropFirst() {
    do {
        let url = URL(fileURLWithPath: name)
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.recognitionLanguages = languages
        req.usesLanguageCorrection = env["OCR_CORRECT"] == "1"
        req.minimumTextHeight = 0.004
        try VNImageRequestHandler(url: url, options: [:]).perform([req])
        var rows = [[String:Any]]()
        var lines = [String]()
        for item in req.results ?? [] {
            let candidates = item.topCandidates(3)
            guard let first = candidates.first else {continue}
            let b = item.boundingBox
            lines.append(first.string)
            rows.append(["text":first.string, "confidence":first.confidence,
                         "alternatives":candidates.dropFirst().map{$0.string},
                         "box":[b.minX,b.minY,b.width,b.height]])
        }
        if rows.isEmpty {throw NSError(domain:"Empty OCR",code:1)}
        let output = url.deletingPathExtension()
        let json = try JSONSerialization.data(withJSONObject:rows,options:[.prettyPrinted])
        try json.write(to:output.appendingPathExtension(tag+".json"), options: .atomic)
        try lines.joined(separator:"\n").write(to:output.appendingPathExtension(tag+".txt"),
                                               atomically:true, encoding:.utf8)
        print(name,lines.count)
    } catch {
        failed = true
        print(name,error)
    }
}
if failed || CommandLine.arguments.count < 2 {exit(1)}
