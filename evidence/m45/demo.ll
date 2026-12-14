target triple = "x86_64-pc-linux-gnu"

define internal i32 @cm.fn.0(i32 %arg0) {
entry:
  %v1 = alloca i32, align 4
  store i32 %arg0, ptr %v1, align 4
  %t1 = load i32, ptr %v1, align 4
  %t2 = load i32, ptr %v1, align 4
  %t3 = mul i32 %t1, %t2
  ret i32 %t3
}

define i32 @main() {
entry:
  %v3 = alloca i32, align 4
  %v4 = alloca i32, align 4
  store i32 0, ptr %v3, align 4
  store i32 1, ptr %v4, align 4
  br label %loop.cond.1
loop.cond.1:
  %t3 = load i32, ptr %v4, align 4
  %aux1 = icmp sle i32 %t3, 3
  %t5 = zext i1 %aux1 to i32
  %aux2 = icmp ne i32 %t5, 0
  br i1 %aux2, label %loop.body.2, label %loop.end.3
loop.body.2:
  %t6 = load i32, ptr %v3, align 4
  %t7 = load i32, ptr %v4, align 4
  %t8 = call i32 @cm.fn.0(i32 %t7)
  %t9 = add i32 %t6, %t8
  store i32 %t9, ptr %v3, align 4
  br label %loop.update.4
loop.update.4:
  %t10 = load i32, ptr %v4, align 4
  %t12 = add i32 %t10, 1
  store i32 %t12, ptr %v4, align 4
  br label %loop.cond.1
loop.end.3:
  %t13 = load i32, ptr %v3, align 4
  %aux3 = icmp ne i32 %t13, 14
  %t15 = zext i1 %aux3 to i32
  %aux4 = icmp ne i32 %t15, 0
  br i1 %aux4, label %if.then.5, label %if.end.7
if.then.5:
  ret i32 1
if.end.7:
  ret i32 0
}

