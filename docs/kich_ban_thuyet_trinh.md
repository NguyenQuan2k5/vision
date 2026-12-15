# Kịch bản thuyết trình: Đăng ký ảnh y sinh

- **Thời lượng dự kiến:** khoảng 15–17 phút, cộng thêm phần hỏi đáp.
- **Phân công gợi ý** (có thể đổi):
  - **Quân:** slide 1–15 (Giới thiệu, Tổng quan, Demons, PSO Affine)
  - **Trường:** slide 16–27 (VoxelMorph, TransMorph, Dữ liệu, Thực nghiệm, Kết luận)
- Phần *in nghiêng trong ngoặc* là ghi chú hành động (chỉ vào đâu, chuyển slide). Phần còn lại là lời nói.

---

## Slide 1 – Trang tiêu đề (~20 giây) · Quân

Chúng em xin chào thầy/cô và các bạn. Chúng em là Nguyễn Ngọc Quân và Nguyễn Ngọc Trường, ngành Khoa học Dữ liệu, Trường Đại học Khoa học Tự nhiên. Hôm nay nhóm em xin trình bày đề tài **Đăng ký ảnh y sinh**.

## Slide 2 – Nội dung (~20 giây)

Bài trình bày gồm 6 phần. Đầu tiên nhóm em giới thiệu bài toán và phát biểu nó dưới dạng toán học. Sau đó là bốn phương pháp nhóm cài đặt, bộ dữ liệu OASIS, kết quả thực nghiệm, và cuối cùng là kết luận.

## Slide 3 – Đăng ký ảnh y sinh là gì? (~50 giây)

Đăng ký ảnh, hay *image registration*, là bài toán **căn chỉnh hai ảnh y tế** sao cho cùng một cấu trúc giải phẫu nằm ở cùng một vị trí trong không gian.

*(Chỉ vào hai ảnh bên trái.)* Ví dụ, ta có hai ảnh MRI não chụp ở hai thời điểm, hoặc của hai người khác nhau. Vị trí, góc chụp và kích thước của não trong hai ảnh không giống nhau. Bộ đăng ký ảnh tìm một phép biến đổi để đưa một ảnh về khớp với ảnh kia. *(Chỉ ảnh bên phải.)* Kết quả là hai ảnh chồng khít lên nhau và có thể so sánh trực tiếp theo từng điểm ảnh.

## Slide 4 – Ứng dụng (~45 giây)

Bài toán này có hai ứng dụng tiêu biểu.

- **Theo dõi bệnh** *(hình 2)*: khi bệnh nhân chụp lại sau vài tháng, ta phải căn chỉnh ảnh mới với ảnh cũ thì mới thấy chính xác khối u lớn lên bao nhiêu.
- **Kết hợp đa phương thức** *(hình 3)*: MRI cho thông tin giải phẫu chi tiết, PET cho thông tin chức năng như mức trao đổi chất. Muốn chồng hai loại ảnh này lên nhau thì trước hết phải đăng ký chúng về cùng một hệ tọa độ.

## Slide 5 – Chuyển sang phần 2 (~5 giây)

Tiếp theo, nhóm em phát biểu bài toán một cách hình thức.

## Slide 6 – Các định nghĩa (~50 giây)

Ta có:

- **Miền ảnh** Ω, nằm trong không gian 2 chiều hoặc 3 chiều.
- **Ảnh cố định** F: ảnh tham chiếu, giữ nguyên.
- **Ảnh di chuyển** M: ảnh cần được biến đổi.
- **Phép biến đổi không gian** φ: ánh xạ mỗi điểm trong miền ảnh sang một điểm khác.

Ảnh di chuyển sau biến đổi được ký hiệu là M∘φ, tức là giá trị tại điểm x được lấy từ ảnh M tại vị trí φ(x).

## Slide 7 – Phát biểu bài toán (~1 phút)

Mục tiêu là tìm phép biến đổi tối ưu φ\*. *(Lần lượt chỉ vào các vòng đỏ.)*

- φ\* là phép biến đổi tốt nhất mà quá trình đăng ký tìm được.
- Ta chỉ tìm φ trong **không gian biến đổi** T, tức tập các phép biến đổi được cho phép, ví dụ chỉ cho phép affine hoặc cho phép biến dạng tự do.
- **Hạng tử sai khác** D đo xem ảnh sau biến đổi còn khác ảnh cố định bao nhiêu.
- **Hạng tử chính quy hóa** R, nhân với hệ số λ, phạt các phép biến đổi quá "méo", để kết quả trơn và hợp lý về mặt giải phẫu.

Như vậy, đăng ký ảnh là bài toán tối ưu cân bằng giữa **khớp tốt** và **biến đổi hợp lý**.

## Slide 8 – Các mô hình biến đổi (~1 phút)

Không gian T có thể chọn theo bốn mức, từ đơn giản đến phức tạp:

- **Cứng (rigid)**: chỉ xoay và tịnh tiến; hình dạng và kích thước giữ nguyên.
- **Affine**: thêm co giãn và trượt, nên ảnh có thể bị kéo xiên như hình 5.
- **Biến dạng (deformable)**: mỗi điểm có một vectơ dịch chuyển u(x) riêng, nên mô tả được biến dạng cục bộ.
- **Vi đồng phôi (diffeomorphic)**: là biến dạng nhưng có thêm ràng buộc phép biến đổi trơn và **khả nghịch**. Lưới không bị gấp nếp, nên cấu trúc giải phẫu không bị xé rách hay chồng chéo.

## Slide 9 – Hạng tử sai khác (~1 phút)

Nhóm em dùng hai độ đo:

- **MSE**: trung bình bình phương hiệu cường độ tại từng voxel. Đơn giản, nhưng nhạy với chênh lệch độ sáng giữa hai lần chụp.
- **NCC**, tương quan chéo chuẩn hóa: trừ đi giá trị trung bình rồi chuẩn hóa, nên không phụ thuộc vào độ sáng và độ tương phản tổng thể. NCC càng gần 1 thì hai ảnh càng khớp. Vì vậy khi tối ưu, ta cực tiểu hóa 1 − NCC.

## Slide 10 – Chuyển sang phần 3 (~5 giây)

Phần tiếp theo là bốn phương pháp nhóm em cài đặt: hai phương pháp cổ điển và hai phương pháp học sâu.

## Slide 11 – Diffeomorphic Demons (~1 phút 15 giây)

Phương pháp đầu tiên là **Diffeomorphic Demons**.

Ý tưởng: mỗi voxel được coi như một "con quỷ" tạo ra lực đẩy. Lực này dựa vào hai thông tin:

- chênh lệch cường độ giữa ảnh cố định và ảnh di chuyển, quyết định **đẩy mạnh hay yếu**;
- gradient của ảnh cố định, quyết định **đẩy theo hướng nào**.

*(Chỉ công thức.)* Mẫu số có thêm hạng tử α² nhân bình phương chênh lệch, để bước cập nhật không bị quá lớn ở những vùng gradient gần bằng 0.

Hai điểm làm nên chữ "diffeomorphic":

1. Không cộng trực tiếp bước cập nhật mà **hợp thành với hàm mũ** của nó. Nhờ đó φ luôn khả nghịch và hạn chế gấp nếp.
2. Sau mỗi bước, trường dịch chuyển được **làm trơn bằng lọc Gauss** với độ lệch chuẩn σ. Đây chính là phần chính quy hóa.

## Slide 12 – Demons: Cài đặt (~1 phút)

Nhóm em cài đặt bằng `DiffeomorphicDemonsRegistrationFilter` của thư viện SimpleITK, với σ = 1.3 và 10 vòng lặp cho ảnh 3D. Đầu ra gồm trường dịch chuyển, ảnh đã đăng ký và tỉ lệ voxel bị gấp nếp.

*(Chỉ hình 8a.)* Đây là kết quả trên một cặp ảnh thật của OASIS, lát cắt giữa. Trong ảnh overlay, màu xanh là ảnh cố định, màu hồng là ảnh di chuyển, vùng xám là vùng đã khớp. NCC tăng từ 0.543 lên 0.685, MSE giảm từ 0.0218 xuống 0.0141, và không có voxel nào bị gấp nếp.

Tuy nhiên, nhìn overlay vẫn thấy lệch toàn cục: hộp sọ màu xanh và màu hồng chưa trùng nhau. Demons giỏi sửa biến dạng nhỏ, cục bộ, nhưng khó bù được độ lệch lớn ban đầu.

## Slide 13 – PSO Affine (~1 phút 15 giây)

Để xử lý lệch toàn cục, phương pháp thứ hai là **PSO Affine**: tìm một phép biến đổi affine bằng **tối ưu bầy đàn**, Particle Swarm Optimization. Thuật toán mô phỏng một đàn hạt cùng đi tìm kiếm trong không gian tham số, và **không cần tính đạo hàm**.

- **Tham số hóa**: mỗi hạt là một vectơ tham số, 6 số cho ảnh 2D và 12 số cho ảnh 3D. Ma trận A được tách thành ma trận xoay R nhân với ma trận tam giác trên S chứa tỉ lệ và độ trượt. Phép biến đổi lấy tâm ảnh c làm gốc, cộng thêm vectơ tịnh tiến t.
- **Hàm mục tiêu**: cực tiểu hóa 1 − NCC giữa ảnh cố định và ảnh sau biến đổi.
- **Không gian tìm kiếm** được giới hạn trong khoảng hợp lý cho MRI não: xoay ±8°, tỉ lệ từ 0.9 đến 1.1, trượt ±0.08, tịnh tiến ±8% kích thước ảnh.

## Slide 14 – PSO Affine: Thuật toán (~1 phút)

*(Chỉ công thức.)* Ở mỗi vòng lặp, vận tốc của hạt i gồm ba thành phần:

- **quán tính** w nhân với vận tốc cũ;
- **kéo về vị trí tốt nhất của chính hạt đó**, p_i;
- **kéo về vị trí tốt nhất của cả bầy**, g.

Sau đó vị trí mới được cắt lại trong biên cho phép. Siêu tham số là w = 0.72 và c1 = c2 = 1.45; với ảnh 3D nhóm em dùng 16 hạt và 30 vòng lặp. Một hạt được khởi tạo tại phép đồng nhất, để kết quả ít nhất không tệ hơn ảnh ban đầu. Để tăng tốc, hàm mục tiêu được tính trên ảnh thu nhỏ 32³, rồi ma trận tối ưu được áp lên ảnh gốc 64³.

*(Chỉ hình 8b.)* Đường hội tụ cho thấy chi phí 1 − NCC giảm dần từ khoảng 0.17 xuống khoảng 0.11 sau 30 vòng lặp.

## Slide 15 – PSO Affine: Kết quả mẫu (~45 giây)

Trên **cùng cặp ảnh** đó, PSO Affine cho kết quả tốt hơn rõ rệt. *(Chỉ overlay cuối.)* Hộp sọ và các cấu trúc bên trong gần như trùng khít. NCC tăng lên 0.825, MSE giảm còn 0.0080. Đặc biệt **Dice**, độ đo mức chồng khớp của các vùng giải phẫu, tăng từ 0.039 lên 0.477. Điều này cho thấy với dữ liệu này, căn chỉnh toàn cục là bước quan trọng nhất.

> **Chuyển người nói:** "Tiếp theo, bạn Trường sẽ trình bày hai phương pháp học sâu."

## Slide 16 – VoxelMorph (~1 phút) · Trường

Hai phương pháp cổ điển phải **giải lại bài toán tối ưu cho từng cặp ảnh**. Các phương pháp học sâu thì khác: chúng **học một hàm** dự đoán trực tiếp trường biến dạng.

*(Chỉ hình 9.)* VoxelMorph nhận cặp ảnh cố định f và ảnh di chuyển m, đưa qua một mạng dạng U-Net g_θ để sinh ra trường đăng ký φ. Một bộ biến đổi không gian (spatial transformer) dùng φ để biến đổi m, tạo ra ảnh đã đăng ký m∘φ. Hàm mất mát gồm hai phần, đúng như bài toán tổng quát ở phần 2:

- **L_sim**: độ giống nhau giữa f và m∘φ;
- **L_smooth**: phạt trường biến dạng không trơn.

Mạng được huấn luyện không cần nhãn. Sau khi huấn luyện, mỗi cặp ảnh mới chỉ cần **một lần lan truyền xuôi** qua mạng.

## Slide 17 – TransMorph (~1 phút)

TransMorph giữ khung tương tự VoxelMorph nhưng thay bộ mã hóa CNN bằng **Swin Transformer**. *(Chỉ hình 10.)*

- Hai ảnh được ghép lại và chia thành các patch.
- Các patch đi qua các khối Swin Transformer với cơ chế attention theo cửa sổ và cửa sổ dịch chuyển, xen kẽ với các bước gộp patch.
- Bộ giải mã gồm các lớp tích chập 3D và lớp tăng độ phân giải, có kết nối tắt từ Transformer và từ các lớp tích chập.

Ưu điểm so với CNN là nắm được **ngữ cảnh không gian tầm xa**, rất hữu ích khi hai ảnh lệch nhau nhiều.

## Slide 18 – Chuyển sang phần 4 (~5 giây)

Tiếp theo là dữ liệu thực nghiệm.

## Slide 19 – Dữ liệu OASIS (~45 giây)

Nhóm em sử dụng **OASIS-1**, bộ dữ liệu MRI não 3D công khai. Đây là ảnh T1-weighted của cả người bình thường và người mắc chứng sa sút trí tuệ. *(Chỉ hình 11: các ảnh có nhãn CN là người bình thường, AD là người mắc Alzheimer.)*

Nhóm em dùng **77 cặp ảnh**, lấy từ 78 đối tượng ở disc 1 và disc 11. Ảnh được chuẩn hóa về độ phân giải 64×64×64 để chạy được trên máy cá nhân. Mỗi ảnh có kèm nhãn phân vùng giải phẫu của FreeSurfer; nhãn này dùng để tính chỉ số Dice.

## Slide 20 – Chuyển sang phần 5 (~5 giây)

Sau đây là phần thực nghiệm.

## Slide 21 – Thiết lập thực nghiệm (~50 giây)

- Cả bốn phương pháp được chạy trên cùng 77 cặp ảnh.
- Demons dùng σ = 1.3 và 10 vòng lặp; PSO dùng 16 hạt, 30 vòng lặp, tính chi phí trên lưới 32³.
- Bốn nhóm độ đo:
  - **MSE và NCC**: đo mức khớp về cường độ;
  - **Dice** trung bình trên 18 cấu trúc giải phẫu: đo mức khớp về giải phẫu. Đây là độ đo quan trọng nhất vì nó phản ánh đúng mục tiêu y khoa;
  - **tỉ lệ gấp nếp**: phép biến đổi có hợp lệ hay không;
  - **thời gian chạy** mỗi cặp.

## Slide 22 – Siêu tham số VoxelMorph và TransMorph (~40 giây)

Hai mô hình học sâu được huấn luyện với cùng cấu hình: 20 epoch, batch size 2, tốc độ học 10⁻³, trọng số làm trơn 0.05.

- VoxelMorph dùng 4 kênh cơ sở.
- TransMorph dùng patch kích thước 8, số chiều nhúng 24, 1 tầng Transformer, 4 đầu attention, bộ giải mã 12 kênh.

Đây là cấu hình nhỏ gọn để phù hợp với ảnh 64³ và tài nguyên tính toán hạn chế.

## Slide 23 – Kết quả định lượng (~1 phút 15 giây)

*(Chỉ bảng 2.)* Trước đăng ký, MSE trung bình là 0.0218, NCC 0.611, Dice 0.136. **Cả bốn phương pháp đều cải thiện** các độ đo này.

- **VoxelMorph** tốt nhất về MSE (0.0089) và NCC (0.827), đồng thời nhanh nhất, khoảng 0.36 giây mỗi cặp, vì chỉ cần một lần chạy mạng.
- **PSO Affine** có **Dice cao nhất**, 0.365, cao hơn khoảng 2,7 lần so với ban đầu. Nhược điểm là chậm nhất, khoảng 2 giây mỗi cặp, vì phải đánh giá hàm mục tiêu cho từng hạt ở mỗi vòng lặp.
- **Demons** cải thiện NCC nhưng Dice tăng ít, vì như đã thấy ở slide 12, nó không bù được lệch toàn cục.
- Hai phương pháp cổ điển đều không có voxel nào bị gấp nếp.

Nhận xét chung: NCC cao chưa chắc Dice cao, tức khớp tốt về độ sáng chưa chắc đã khớp tốt về giải phẫu.

## Slide 24 – So sánh bốn phương pháp (~40 giây)

Biểu đồ này tóm tắt bảng trước một cách trực quan:

- MSE và NCC của ba phương pháp PSO, VoxelMorph, TransMorph khá sát nhau; Demons kém nhất.
- Ở Dice, PSO Affine vượt trội.
- Về thời gian, hai mô hình học sâu nhanh nhất, PSO chậm nhất.

## Slide 25 – Chuyển sang phần 6 (~5 giây)

Cuối cùng là phần kết luận.

## Slide 26 – Kết luận (~45 giây)

Tóm lại, nhóm em đã:

- tìm hiểu và phát biểu bài toán đăng ký ảnh y sinh dưới dạng bài toán tối ưu;
- cài đặt và so sánh bốn phương pháp tiêu biểu: hai phương pháp cổ điển là Diffeomorphic Demons và PSO Affine, hai phương pháp học sâu là VoxelMorph và TransMorph;
- thực nghiệm trên 77 cặp MRI não 3D của OASIS-1, đánh giá bằng nhiều độ đo và trực quan hóa kết quả.

Kết quả cho thấy mỗi hướng có ưu điểm riêng. Học sâu nhanh và khớp cường độ tốt. Căn chỉnh affine toàn cục bằng PSO lại đóng vai trò quan trọng cho độ khớp giải phẫu. Hướng phát triển tiếp theo là kết hợp hai bước: căn chỉnh affine trước, rồi đăng ký biến dạng sau.

## Slide 27 – Cảm ơn (~10 giây)

Phần trình bày của nhóm em đến đây là kết thúc. Chúng em xin cảm ơn thầy/cô và các bạn đã lắng nghe, và rất mong nhận được câu hỏi và góp ý.

---

## Phụ lục: Câu hỏi có thể gặp và gợi ý trả lời

1. **Tại sao Dice của Demons thấp dù NCC tăng?**
   Demons chỉ hiệu chỉnh biến dạng cục bộ và chỉ chạy 10 vòng lặp. Khi hai não lệch nhau lớn về vị trí, góc và kích thước, nó không kéo được cả khối về đúng chỗ. NCC tăng vì cường độ cục bộ khớp hơn, nhưng các vùng giải phẫu vẫn chưa chồng lên nhau. Cách khắc phục là chạy PSO Affine trước rồi mới chạy Demons.

2. **Tại sao PSO mà không dùng gradient descent?**
   Hàm 1 − NCC theo tham số affine không lồi và có nhiều cực tiểu địa phương. PSO tìm kiếm song song với nhiều hạt, không cần đạo hàm, và dễ cài đặt.

3. **Thời gian của VoxelMorph/TransMorph có so sánh công bằng với Demons/PSO không?**
   Không hoàn toàn. Thời gian của mô hình học sâu chỉ là thời gian suy luận, chưa tính thời gian huấn luyện. Ngoài ra hai nhóm phương pháp có thể chạy trên phần cứng khác nhau (CPU hay GPU). Trước khi thuyết trình, nhóm cần thống nhất và nói rõ điểm này.

4. **Gấp nếp là gì, tại sao quan trọng?**
   Là những voxel có định thức Jacobian của φ nhỏ hơn hoặc bằng 0, tức tại đó phép biến đổi lật ngược hoặc ép một vùng về 0 thể tích. Điều này vô lý về mặt giải phẫu. Phép affine với định thức dương thì không bao giờ gấp nếp; Demons nhờ cập nhật vi đồng phôi nên cũng đạt 0%.

5. **Tại sao giảm ảnh về 64³?**
   Để chạy được trên máy cá nhân trong thời gian hợp lý với 77 cặp × 4 phương pháp. Ảnh gốc là 256³, lớn hơn 64 lần.
