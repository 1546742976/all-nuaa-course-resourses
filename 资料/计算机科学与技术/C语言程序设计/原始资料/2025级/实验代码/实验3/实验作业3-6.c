#include <stdio.h>

int main()
{
	int n;
	int i=1;
	double answer=1;
	printf("请输入一个正整数：\n");
	scanf("%d",&n);
	for(i=1;i<=n;i++){
		answer=answer*2*i/(2*i-1);
		answer=answer*2*i/(2*i+1);
	}
	printf("answer is %f",answer*2);
	return 0; 
}
