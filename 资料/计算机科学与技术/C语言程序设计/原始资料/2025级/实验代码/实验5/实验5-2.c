#include <stdio.h>
int fact(int x);

int main()
{
	int n,i=1,sum=0;
	printf("请输入一个正整数\n");
	scanf("%d",&n);
	for(i=1;i<=n;i++){
		sum=sum+fact(i);
	}
	printf("sum is %d",sum);
	return 0;
}

int fact(int x){
	int i,sum=1;
	for(i=1;i<=x;i++){
		sum=sum*i;
	}
	return sum;
}
