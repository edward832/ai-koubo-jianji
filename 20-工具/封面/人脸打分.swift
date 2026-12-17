// 口播剪辑 封面：给候选帧打「人脸质量分」并给出脸框（macOS 自带 Vision，本机、免费）。
// 用法：swift 人脸打分.swift 图1 图2 ...   每行输出一条 JSON：{"图":路径,"分":0-1,"脸":[x,y,w,h]（左上原点、像素）}
import Foundation
import Vision
import CoreImage

for path in CommandLine.arguments.dropFirst() {
    guard let ci = CIImage(contentsOf: URL(fileURLWithPath: path)) else { continue }
    let W = ci.extent.width, H = ci.extent.height
    let h = VNImageRequestHandler(ciImage: ci)
    let q = VNDetectFaceCaptureQualityRequest()
    let lm = VNDetectFaceLandmarksRequest()
    try? h.perform([q, lm])
    guard let f = (q.results ?? []).max(by: { $0.boundingBox.width < $1.boundingBox.width }) else {
        print("{\"图\":\"\(path)\",\"分\":0}"); continue
    }
    let b = f.boundingBox
    var eye: Double = -1
    if let l = (lm.results ?? []).first?.landmarks, let le = l.leftEye, let re = l.rightEye {
        func open(_ r: VNFaceLandmarkRegion2D) -> Double {
            let ys = r.normalizedPoints.map { Double($0.y) }, xs = r.normalizedPoints.map { Double($0.x) }
            return (ys.max()! - ys.min()!) / max(0.0001, xs.max()! - xs.min()!)
        }
        eye = (open(le) + open(re)) / 2
    }
    let x = b.minX * W, y = (1 - b.maxY) * H, w = b.width * W, hh = b.height * H
    print("{\"图\":\"\(path)\",\"分\":\(f.faceCaptureQuality ?? 0),\"睁眼\":\(eye),\"脸\":[\(Int(x)),\(Int(y)),\(Int(w)),\(Int(hh))]}")
}
