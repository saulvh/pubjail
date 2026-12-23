class Pubjail < Formula
  desc "Run flutter build and flutter run inside the macOS sandbox"
  homepage "https://github.com/saulvh/pubjail"
  url "https://github.com/saulvh/pubjail.git", tag: "v0.4.0", revision: "73781ebdc51293d6ed4cd46745cd07fbe794dda8"
  version "0.4.0"
  license "MIT"
  head "https://github.com/saulvh/pubjail.git", branch: "main"

  depends_on :macos

  def install
    libexec.install "bin", "lib", "allow.txt"
    bin.install_symlink libexec/"bin/pubjail"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/pubjail --version")
  end
end
