# S-015 spot check (no judgement)

15 random sentences per direction, `random.Random(20261111)`, beam 1 / greedy, 2 threads. Source and reference from `eval_sentences.jsonl`.

## vi→en

### t1-05-1
- source: Theo nhật ký hệ thống, có bốn mươi bảy đơn hàng bị tính trùng trong vòng ba ngày.
- reference: According to the system logs, forty-seven orders were charged twice over a three-day period.
- envit5 greedy (M1 engine): According to the system log, there were forty - seven orders that were double - booked within three days.
- NLLB-600M b1: According to the system log, there were 47 orders infected within three days.
- NLLB-1.3B b1: According to the system log, there were forty-seven matched orders in three days.
- MADLAD-3B b1: According to the system log, there were forty-seven orders that were duplicated within three days.

### t1-07-4
- source: Trong khoảng thời gian đó, trang web sẽ được chuyển sang chế độ bảo trì.
- reference: During that period, the website will be placed in maintenance mode.
- envit5 greedy (M1 engine): During this time, the site will be put into maintenance mode.
- NLLB-600M b1: During that time, the site will be moved to maintenance mode.
- NLLB-1.3B b1: During that time, the site will be put into maintenance mode.
- MADLAD-3B b1: During that time, the website will be switched to maintenance mode.

### t1-11-4
- source: Nhưng nếu kéo dài hơn thì bên an ninh sẽ không đồng ý.
- reference: But if we extend it, the security team won't agree.
- envit5 greedy (M1 engine): But if it goes on longer, security won't agree.
- NLLB-600M b1: But if it lasts longer, security won't agree.
- NLLB-1.3B b1: But if it takes longer, the security will not agree.
- MADLAD-3B b1: But if it takes longer, the security will not agree.

### t1-17-4
- source: Mình sẽ cập nhật bảng công việc ngay hôm nay.
- reference: I'll update the task board today.
- envit5 greedy (M1 engine): I'll update my workbook today.
- NLLB-600M b1: I'm going to update the worksheet today.
- NLLB-1.3B b1: I'll update the work schedule today.
- MADLAD-3B b1: I'll update the job list today.

### t2-02-2
- source: Chị vui lòng cho em xem hộ chiếu để em làm thủ tục nhận phòng nhé.
- reference: Could I see your passport, please, so I can check you in?
- envit5 greedy (M1 engine): Would you show me your passport so I can check in?
- NLLB-600M b1: I'll show you my passport, please, so you can do the procedure.
- NLLB-1.3B b1: I'd like to see your passport so I can check in.
- MADLAD-3B b1: Please show me your passport so I can check in.

### t2-10-1
- source: Dạ, em thành thật xin lỗi chị vì sự bất tiện này ạ.
- reference: I sincerely apologize for the inconvenience.
- envit5 greedy (M1 engine): Yes, I'm really sorry for the inconvenience.
- NLLB-600M b1: Oh, I'm really sorry for the inconvenience.
- NLLB-1.3B b1: Yes, I sincerely apologize for the inconvenience.
- MADLAD-3B b1: Yes, I'm sincerely sorry for the inconvenience.

### t2-12-1
- source: Dạ, em ghi nhận rồi ạ.
- reference: Certainly, I've noted it.
- envit5 greedy (M1 engine): Yes, I've got it.
- NLLB-600M b1: Yeah, I got it.
- NLLB-1.3B b1: Yeah, I got it.
- MADLAD-3B b1: Yes, I've noted it.

### t2-18-2
- source: Xe đưa đón sẽ đến cổng chính lúc năm giờ chiều.
- reference: The shuttle will arrive at the main entrance at five in the afternoon.
- envit5 greedy (M1 engine): The shuttle will arrive at the main gate at 5:00 p.m.
- NLLB-600M b1: The shuttle will arrive at the main gate at five o'clock.
- NLLB-1.3B b1: The shuttle will arrive at the main gate at 5:00 p.m.
- MADLAD-3B b1: The pick-up will be at the main gate at 5:00.

### t3-01-2
- source: Tao đang tính đi đâu đó cho đỡ chán.
- reference: I'm thinking of going somewhere so I don't get bored.
- envit5 greedy (M1 engine): I'm thinking of going somewhere to get bored.
- NLLB-600M b1: I'm thinking of going somewhere to get bored.
- NLLB-1.3B b1: I'm thinking of going somewhere to get bored.
- MADLAD-3B b1: I'm thinking of going somewhere to get some bored.

### t3-11-3
- source: Có điều tuần rồi tao bị giao cái dự án gấp.
- reference: The thing is, last week I got assigned an urgent project.
- envit5 greedy (M1 engine): Only last week I got a big, big, big project.
- NLLB-600M b1: I've been assigned the project for a week.
- NLLB-1.3B b1: I got a rush job last week.
- MADLAD-3B b1: I got a project last week that was a little bit of a rush.

### t3-13-1
- source: Chốt!
- reference: Deal!
- envit5 greedy (M1 engine): Stop!
- NLLB-600M b1: The key!
- NLLB-1.3B b1: The key!
- MADLAD-3B b1: - Stop!

### t3-13-5
- source: Hên là mình đi buổi sáng.
- reference: Lucky we're going in the morning.
- envit5 greedy (M1 engine): Good thing we're leaving in the morning.
- NLLB-600M b1: Remember, I left in the morning.
- NLLB-1.3B b1: I'm leaving in the morning.
- MADLAD-3B b1: I'm going in the morning.

### t3-15-1
- source: Được chứ, càng đông càng vui.
- reference: Sure, the more the merrier.
- envit5 greedy (M1 engine): Sure, the more the merrier.
- NLLB-600M b1: All right, the more the merrier.
- NLLB-1.3B b1: All right, the more the merrier.
- MADLAD-3B b1: Okay, the more the better.

### t4-10-1
- source: Một câu hỏi nữa từ phía khán giả.
- reference: Another question from the audience.
- envit5 greedy (M1 engine): One more question from the audience.
- NLLB-600M b1: Another question from the audience.
- NLLB-1.3B b1: One more question from the audience.
- MADLAD-3B b1: One more question from the audience.

### t4-19-2
- source: Tóm lại, hôm nay chúng ta đã nghe về pin, chi phí, an toàn và tái chế.
- reference: In short, today we heard about batteries, costs, safety and recycling.
- envit5 greedy (M1 engine): So, in conclusion, we've heard about batteries today, cost, safety and recycling.
- NLLB-600M b1: In short, today we heard about batteries, cost, safety and recycling.
- NLLB-1.3B b1: So in summary, today we've heard about batteries, cost, safety and recycling.
- MADLAD-3B b1: So, in summary, we've heard about batteries, costs, safety and recycling today.

## en→vi

### t1-14-1
- source: Sure, I'll send you our internal guide today.
- reference: Được, hôm nay tôi sẽ gửi chị bản hướng dẫn nội bộ của chúng tôi.
- envit5 greedy (M1 engine): Chắc chắn rồi, tôi sẽ gửi hướng dẫn nội bộ cho anh hôm nay.
- NLLB-600M b1: Chắc chắn, tôi sẽ gửi hướng dẫn nội bộ cho anh hôm nay.
- NLLB-1.3B b1: Chắc chắn, hôm nay tôi sẽ gửi cho anh hướng dẫn viên nội bộ của chúng tôi.
- MADLAD-3B b1: Được rồi, tôi sẽ gửi cho anh hướng dẫn nội bộ hôm nay.

### t1-20-4
- source: Bye for now.
- reference: Hẹn gặp lại chị.
- envit5 greedy (M1 engine): Tạm biệt nhé.
- NLLB-600M b1: Chào anh.
- NLLB-1.3B b1: Tạm biệt.
- MADLAD-3B b1: Tạm biệt.

### t2-03-3
- source: It's one large suitcase and a small backpack.
- reference: Có một vali lớn và một ba lô nhỏ.
- envit5 greedy (M1 engine): Một va li lớn và một cái ba lô nhỏ.
- NLLB-600M b1: Đó là một chiếc vali lớn và một chiếc túi xách nhỏ.
- NLLB-1.3B b1: Đó là một cái vali lớn và một cái ba lô nhỏ.
- MADLAD-3B b1: Một cái va li lớn và một cái ba lô nhỏ.

### t2-03-4
- source: And is there somewhere nearby I can get a coffee?
- reference: Và quanh đây có chỗ nào uống cà phê được không?
- envit5 greedy (M1 engine): Và có chỗ nào gần đây tôi có thể uống cà phê không?
- NLLB-600M b1: Và có chỗ nào gần đó tôi có thể uống cà phê không?
- NLLB-1.3B b1: Và có nơi nào gần đây tôi có thể uống cà phê không?
- MADLAD-3B b1: Có chỗ nào gần đây để tôi uống cà phê không?

### t2-07-2
- source: Actually, is it possible to check out a little later on that day?
- reference: Mà thật ra, hôm đó tôi có thể trả phòng muộn hơn một chút không?
- envit5 greedy (M1 engine): Thật ra, có thể kiểm tra muộn hơn một chút vào ngày hôm đó không?
- NLLB-600M b1: Thực ra, có thể kiểm tra được một chút sau đó vào ngày đó không?
- NLLB-1.3B b1: Thực ra, có thể kiểm tra lại sau đó một chút vào ngày đó không?
- MADLAD-3B b1: Thực ra, có thể check out muộn hơn một chút không?

### t2-09-2
- source: I'm sorry to bother you, but the room next door was very loud last night.
- reference: Xin lỗi đã làm phiền, nhưng phòng bên cạnh đêm qua rất ồn.
- envit5 greedy (M1 engine): Xin lỗi đã làm phiền, nhưng tối qua phòng bên cạnh ồn quá.
- NLLB-600M b1: Tôi xin lỗi phải chọc bụi, nhưng phòng bên cạnh rất lớn đêm qua.
- NLLB-1.3B b1: Tôi xin lỗi vì đã làm phiền, nhưng phòng bên kia rất ồn ào tối qua.
- MADLAD-3B b1: Xin lỗi vì đã làm phiền, nhưng phòng kế bên rất ồn tối qua.

### t2-09-3
- source: There was music until almost two in the morning.
- reference: Có nhạc đến gần hai giờ sáng.
- envit5 greedy (M1 engine): Có âm nhạc cho đến gần hai giờ sáng.
- NLLB-600M b1: Có âm nhạc cho đến gần hai giờ sáng.
- NLLB-1.3B b1: Có nhạc cho đến gần 2 giờ sáng.
- MADLAD-3B b1: Có nhạc đến gần 2 giờ sáng.

### t3-04-3
- source: He said the broth takes twelve hours to make.
- reference: Ổng nói nước dùng phải nấu mười hai tiếng.
- envit5 greedy (M1 engine): Ông ấy nói nước dùng mất 12 tiếng để nấu.
- NLLB-600M b1: Ông ấy nói rằng nước ép mất 12 giờ để làm.
- NLLB-1.3B b1: Ông ấy nói nước dùng phải mất 12 tiếng để làm.
- MADLAD-3B b1: Ông ta nói nước dùng cần 12 tiếng để làm.

### t3-06-5
- source: Maybe a coffee, or a walk by the river?
- reference: Có thể uống cà phê, hoặc đi dạo ven sông?
- envit5 greedy (M1 engine): Có thể là một ly cà phê, hoặc đi dạo bên bờ sông?
- NLLB-600M b1: Có thể uống cà phê hay đi dạo bên sông?
- NLLB-1.3B b1: Có lẽ một tách cà phê, hoặc đi dạo bên sông?
- MADLAD-3B b1: Có lẽ là một cốc cà phê, hay đi bộ bên sông?

### t3-12-5
- source: And if you need help with anything, you know I'm just a call away.
- reference: Còn nếu mày cần giúp gì, mày biết tao chỉ cách một cuộc gọi thôi.
- envit5 greedy (M1 engine): Và nếu anh cần giúp đỡ bất cứ điều gì, anh biết là tôi chỉ cần gọi một cuộc gọi.
- NLLB-600M b1: Và nếu anh cần giúp đỡ với bất cứ điều gì, anh biết tôi chỉ còn một cuộc gọi.
- NLLB-1.3B b1: Và nếu anh cần giúp đỡ với bất cứ điều gì, anh biết tôi chỉ cách đó một cuộc gọi thôi.
- MADLAD-3B b1: Và nếu cô cần giúp gì, cô biết tôi chỉ cần gọi điện.

### t3-16-4
- source: Even your pho.
- reference: Kể cả tô phở của mày.
- envit5 greedy (M1 engine): Kể cả pho của anh.
- NLLB-600M b1: Ngay cả pho của anh.
- NLLB-1.3B b1: Ngay cả con của anh.
- MADLAD-3B b1: Thậm chí là pho của anh.

### t3-20-1
- source: Bye, yeah.
- reference: Tạm biệt nhé.
- envit5 greedy (M1 engine): Bye, yeah.
- NLLB-600M b1: Chào, đúng rồi.
- NLLB-1.3B b1: Tạm biệt, vâng.
- MADLAD-3B b1: Tạm biệt, yeah.

### t4-02-2
- source: Solar panels produce electricity only when the sun is shining, but people use most of their electricity in the evening.
- reference: Tấm pin mặt trời chỉ sản xuất điện khi có nắng, nhưng người ta dùng phần lớn điện vào buổi tối.
- envit5 greedy (M1 engine): Tấm pin mặt trời chỉ tạo ra điện khi mặt trời chiếu sáng, nhưng mọi người sử dụng hầu hết điện vào buổi tối.
- NLLB-600M b1: Các tấm pin mặt trời chỉ sản xuất điện khi mặt trời sáng, nhưng người ta sử dụng phần lớn điện vào buổi tối.
- NLLB-1.3B b1: Các tấm pin mặt trời chỉ sản xuất điện khi mặt trời chiếu sáng, nhưng mọi người sử dụng hầu hết điện vào buổi tối.
- MADLAD-3B b1: Tấm pin mặt trời chỉ sản xuất điện khi mặt trời chiếu sáng, nhưng người ta sử dụng hầu hết điện của họ vào buổi tối.

### t4-05-3
- source: They tolerate temperatures up to about sixty degrees Celsius, although performance drops and aging accelerates in sustained heat.
- reference: Chúng chịu được nhiệt độ lên đến khoảng sáu mươi độ C, mặc dù hiệu suất giảm và quá trình lão hóa nhanh hơn khi nóng kéo dài.
- envit5 greedy (M1 engine): Chúng chịu được nhiệt độ lên tới khoảng 60 độ C, mặc dù hiệu suất giảm và lão hoá tăng tốc trong nhiệt độ duy trì.
- NLLB-600M b1: Chúng chịu được nhiệt độ lên đến khoảng sáu mươi độ C, mặc dù hiệu suất giảm và lão hóa tăng tốc trong nhiệt liên tục.
- NLLB-1.3B b1: Chúng chịu được nhiệt độ lên đến khoảng sáu mươi độ C, mặc dù hiệu suất giảm và lão hóa tăng tốc trong nhiệt độ bền vững.
- MADLAD-3B b1: Chúng chịu được nhiệt độ lên đến khoảng sáu mươi độ C, mặc dù hiệu suất giảm và lão hóa gia tăng trong nhiệt độ kéo dài.

### t4-11-3
- source: With islanding, you typically choose a set of essential circuits, such as the refrigerator, lights and internet router.
- reference: Với tách lưới, bạn thường chọn một nhóm mạch thiết yếu, như tủ lạnh, đèn và bộ định tuyến internet.
- envit5 greedy (M1 engine): Với đảo, bạn thường chọn một bộ mạch thiết yếu, chẳng hạn như tủ lạnh, đèn và bộ định tuyến internet.
- NLLB-600M b1: Với islanding, bạn thường chọn một bộ mạch thiết yếu, chẳng hạn như tủ lạnh, đèn và bộ định tuyến internet.
- NLLB-1.3B b1: Với đảo, bạn thường chọn một bộ mạch thiết yếu, chẳng hạn như tủ lạnh, đèn và bộ định tuyến internet.
- MADLAD-3B b1: Với đảo, bạn thường chọn một tập hợp các mạch cơ bản, chẳng hạn như tủ lạnh, đèn và router internet.
